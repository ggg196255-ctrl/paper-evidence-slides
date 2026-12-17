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

def audit(deck, template=None, pdf=None, previews=None, min_font_pt=12):
    report = {"deck": str(deck), "checks": {}, "warnings": []}
    try:
        z = zipfile.ZipFile(deck); bad = z.testzip(); names = z.namelist()
    except (zipfile.BadZipFile, OSError) as exc:
        return {"deck": str(deck), "all_pass": False, "error": str(exc), "checks": {"package": {"pass": False}}}
    slides = sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)); notes = sorted(n for n in names if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", n))
    report["slide_count"] = len(slides); report["checks"]["package"] = {"measured": bad, "pass": bad is None}
    report["checks"]["notes_present"] = {"measured": len(notes), "required": len(slides), "pass": len(notes) == len(slides)}
    pres = ET.fromstring(z.read("ppt/presentation.xml")); size = pres.find(P + "sldSz"); width, height = int(size.get("cx")), int(size.get("cy")); out_of_bounds = []; small_fonts = []; fonts = set()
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

