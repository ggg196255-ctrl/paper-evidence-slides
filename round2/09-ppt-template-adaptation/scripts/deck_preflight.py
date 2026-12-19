"""OOXML and render preflight for template-adapted academic decks."""
import argparse, glob, hashlib, json, re, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
CRITICAL = ("ppt/theme/", "ppt/slideMasters/", "ppt/slideLayouts/")
def sha_bytes(value): return hashlib.sha256(value).hexdigest()
def parts(path, prefixes):
    with zipfile.ZipFile(path) as z: return {n: sha_bytes(z.read(n)) for n in z.namelist() if n.startswith(prefixes)}
def page_count_pdf(path): return len(re.findall(rb"/Type\s*/Page(?!s)\b", Path(path).read_bytes()))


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


def inspect_pages(z, slides, checks, template, policy, size):
    policy = policy or {}
    allowed = policy.get("layouts", {})
    if set(policy) - {"layouts", "canvas_emu"} or set(allowed) - {str(i+1) for i in range(len(slides))}:
        raise ValueError("Unknown policy key or slide number")
    notes = [one(z, slide, "notesSlide") for slide in slides]
    checks["notes_present"] = {"required":len(slides),"measured":len(set(notes)),"pass":len(set(notes)) == len(slides)}
    target = policy.get("canvas_emu")
    if target == "template":
        with zipfile.ZipFile(template) as source:
            box = ET.fromstring(source.read(PRES)).find(P+"sldSz")
            target = [int(box.attrib[k]) for k in ("cx","cy")]
    checks["canvas_emu"] = {"required":target or "positive", "measured":size,
                            "pass":min(size)>0 and (target is None or target == size)}
    originals = parts(template, CRITICAL) if template else {}
    masters = set(links(z, PRES, "slideMaster").values())
    rows = []
    for index, slide in enumerate(slides, 1):
        layout = one(z, slide, "slideLayout")
        master = one(z, layout, "slideMaster")
        theme = one(z, master, "theme")
        valid = master in masters and layout in links(z, master, "slideLayout").values()
        if template:
            valid &= all(path in originals for path in (layout, master, theme))
        options = allowed.get(str(index))
        if options is not None:
            valid &= isinstance(options, list) and layout in options
        rows.append({"page":index, "slide":slide, "layout":layout, "master":master,
                     "theme":theme, "pass":valid})
    checks["inheritance"] = {"required":allowed, "measured":rows, "pass":all(r["pass"] for r in rows)}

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
        inspect_pages(z, slides, checks, template, policy, [width,height])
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
    report["checks"]["shapes_inside_canvas"] = {"measured": out_of_bounds, "required": "none", "pass": not out_of_bounds}; report["checks"]["minimum_direct_font"] = {"measured": small_fonts, "required": min_font_pt, "pass": not small_fonts}; report["fonts_declared"] = sorted(fonts); report["media_count"] = sum(n.startswith("ppt/media/") for n in names)
    if template:
        before, after = parts(template, CRITICAL), parts(deck, CRITICAL); changed = sorted(n for n, value in before.items() if after.get(n) != value); report["checks"]["template_critical_parts"] = {"measured": changed, "required": "unchanged", "pass": not changed}
    if pdf:
        measured = page_count_pdf(pdf) if Path(pdf).is_file() else None; report["checks"]["pdf_page_count"] = {"measured": measured, "required": len(slides), "pass": measured == len(slides)}
    if previews:
        count = len(glob.glob(previews)); report["checks"]["preview_count"] = {"measured": count, "required": len(slides), "pass": count == len(slides)}
    z.close(); report["warnings"].append("Inherited font sizes and visual clipping require inspection of the real render."); report["all_pass"] = all(item["pass"] for item in report["checks"].values()); return report

def main():
    parser = argparse.ArgumentParser(); parser.add_argument("deck", type=Path); parser.add_argument("report", type=Path); parser.add_argument("--template", type=Path); parser.add_argument("--pdf", type=Path); parser.add_argument("--previews"); parser.add_argument("--min-font-pt", type=float, default=12); parser.add_argument("--policy", type=Path); args = parser.parse_args()
    args.report.write_text(json.dumps(audit(args.deck, args.template, args.pdf, args.previews, args.min_font_pt, json.loads(args.policy.read_text(encoding="utf-8-sig")) if args.policy else None), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__": main()

