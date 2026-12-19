"""OOXML and render preflight for editable academic decks."""
import argparse, glob, hashlib, json, re, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
CRITICAL = ("ppt/theme/", "ppt/slideMasters/", "ppt/slideLayouts/")

def sha_bytes(value): return hashlib.sha256(value).hexdigest()
def parts(path, prefixes):
    with zipfile.ZipFile(path) as z: return {n: sha_bytes(z.read(n)) for n in z.namelist() if n.startswith(prefixes)}
def page_count_pdf(path):
    data = Path(path).read_bytes(); return len(re.findall(rb"/Type\s*/Page(?!s)\b", data))


import posixpath
from urllib.parse import unquote

R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PRES = "ppt/presentation.xml"

def links(z, source, kind):
    parent, name = posixpath.split(source)
    rels = ET.fromstring(z.read(posixpath.join(parent, "_rels", name + ".rels")))
    result = {}
    seen = set()
    for rel in rels:
        rid = rel.attrib["Id"]
        if rid in seen:
            raise ValueError("Duplicate relationship ID in " + source)
        seen.add(rid)
        if rel.get("Type") != R + "/" + kind:
            continue
        if rel.get("TargetMode", "Internal") != "Internal":
            raise ValueError("External " + kind)
        path = posixpath.normpath(posixpath.join(parent, unquote(rel.attrib["Target"]))).lstrip("/")
        tag = {"slide":"sld", "notesSlide":"notes", "slideLayout":"sldLayout",
               "slideMaster":"sldMaster", "theme":"theme"}[kind]
        if ET.fromstring(z.read(path)).tag != (A if kind == "theme" else P) + tag:
            raise ValueError("Wrong target type " + path)
        result[rid] = path
    return result

def one(z, source, kind):
    targets = links(z, source, kind)
    if len(targets) != 1:
        raise ValueError(source + " needs one " + kind)
    return next(iter(targets.values()))

def ordered(z, pres):
    targets = links(z, PRES, "slide")
    slides = [targets[node.attrib["{" + R + "}id"]] for node in pres.findall(P+"sldIdLst/"+P+"sldId")]
    if not slides or len(set(slides)) != len(slides):
        raise ValueError("Missing or duplicate slides")
    return slides


def inspect_pages(z, slides, checks):
    rows = []
    for index, slide in enumerate(slides, 1):
        row = {"page": index, "slide": slide, "pass": False}
        rows.append(row)
        try:
            note = one(z, slide, "notesSlide")
            row["notes"] = note
            if one(z, note, "slide") != slide:
                raise ValueError("Incorrect backlink")
            body = []
            for shape in ET.fromstring(z.read(note)).iter(P+"sp"):
                ph = shape.find(P+"nvSpPr/"+P+"nvPr/"+P+"ph")
                if ph is not None and ph.get("type") == "body":
                    body.extend(t.text or "" for t in shape.findall(P+"txBody/"+A+"p/"+A+"r/"+A+"t"))
            content = re.sub(r"[\s\u200b\ufeff]+", "", "".join(body))
            number = re.fullmatch(r"(?i)(?:slide|page|第)?(\d+)(?:页)?(?:/(\d+))?", content)
            row["characters"] = len(content)
            row["pass"] = bool(content) and not (number and (int(number[1]) == index or content != number[1]))
        except (ValueError, KeyError, ET.ParseError) as exc:
            row["error"] = str(exc)
    checks["notes_present"] = {"required":"linked notes body with speaker text per slide",
                               "measured":rows, "pass":all(row["pass"] for row in rows)}

def audit(deck, template=None, pdf=None, previews=None, min_font_pt=12, policy=None):
    report = {"deck": str(deck), "checks": {}, "warnings": []}
    try:
        z = zipfile.ZipFile(deck); bad = z.testzip(); names = z.namelist()
    except (zipfile.BadZipFile, OSError) as exc:
        return {"deck": str(deck), "all_pass": False, "error": str(exc), "checks": {"package": {"pass": False}}}
    try:
        pres = ET.fromstring(z.read(PRES))
        size = pres.find(P+"sldSz")
        width, height = int(size.get("cx")), int(size.get("cy"))
        slides = ordered(z, pres)
        report["slide_count"] = len(slides)
        checks = report["checks"]
        checks["package"] = {"measured":bad, "pass":bad is None and len(names)==len(set(names))}
        inspect_pages(z, slides, checks)
    except (KeyError, AttributeError, TypeError, ValueError, ET.ParseError, OSError, zipfile.BadZipFile) as exc:
        z.close()
        report["checks"]["relationships"] = {"required":"valid internal links and policy","measured":str(exc),"pass":False}
        report["all_pass"] = False
        return report
    out_of_bounds = []; small_fonts = []; fonts = set()
    for slide_no, name in enumerate(slides, 1):
        root = ET.fromstring(z.read(name))
        for xfrm in root.iter(A + "xfrm"):
            off, ext = xfrm.find(A + "off"), xfrm.find(A + "ext")
            if off is not None and ext is not None:
                x, y, w, h = map(int, (off.get("x"), off.get("y"), ext.get("cx"), ext.get("cy")))
                if x < 0 or y < 0 or x + w > width or y + h > height: out_of_bounds.append({"slide": slide_no, "box": [x, y, w, h]})
        for node in root.iter():
            if node.tag in (A + "rPr", A + "defRPr") and node.get("sz"):
                points = int(node.get("sz")) / 100
                if points < min_font_pt: small_fonts.append({"slide": slide_no, "points": points})
            if node.tag in (A + "latin", A + "ea", A + "cs") and node.get("typeface"): fonts.add(node.get("typeface"))
    report["checks"]["shapes_inside_canvas"] = {"measured": out_of_bounds, "required": "none", "pass": not out_of_bounds}
    report["checks"]["minimum_direct_font"] = {"measured": small_fonts, "required": min_font_pt, "pass": not small_fonts}
    report["fonts_declared"] = sorted(fonts); report["media_count"] = sum(n.startswith("ppt/media/") for n in names)
    if template:
        before, after = parts(template, CRITICAL), parts(deck, CRITICAL); changed = sorted(n for n, value in before.items() if after.get(n) != value)
        report["checks"]["template_critical_parts"] = {"measured": changed, "required": "unchanged", "pass": not changed}
    if pdf:
        measured = page_count_pdf(pdf) if Path(pdf).is_file() else None
        report["checks"]["pdf_page_count"] = {"measured": measured, "required": len(slides), "pass": measured == len(slides)}
    if previews:
        count = len(glob.glob(previews)); report["checks"]["preview_count"] = {"measured": count, "required": len(slides), "pass": count == len(slides)}
    z.close(); report["warnings"].append("Direct OOXML font sizes do not resolve inherited master sizes; inspect the real render.")
    report["all_pass"] = all(item["pass"] for item in report["checks"].values()); return report

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("deck", type=Path); parser.add_argument("report", type=Path); parser.add_argument("--template", type=Path); parser.add_argument("--pdf", type=Path); parser.add_argument("--previews"); parser.add_argument("--min-font-pt", type=float, default=12); args = parser.parse_args()
    result = audit(args.deck, args.template, args.pdf, args.previews, args.min_font_pt); args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__": main()

