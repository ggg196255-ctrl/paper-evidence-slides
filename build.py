"""Backward-compatible entry point; the maintained implementation is pipeline.py."""

if __name__ == "__main__":
    from pipeline import main as pipeline_main
    pipeline_main()
    raise SystemExit
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

import pptx
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.util import Inches

TITLE = {PH.TITLE, PH.CENTER_TITLE, PH.VERTICAL_TITLE}
BODY = {PH.BODY, PH.OBJECT, PH.SUBTITLE, PH.VERTICAL_BODY}


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).split())


def audit(plan, root):
    sources = {}
    for key, path in plan["sources"].items():
        file = root / path
        pages = file.read_text(encoding="utf-8-sig").split("\f")
        sources[key] = {"path": str(file), "pages": pages}
    if not plan["slides"]:
        raise ValueError("The plan contains no slides.")
    evidence_map = []
    for number, slide in enumerate(plan["slides"], 1):
        anchors = slide["evidence"]
        if not anchors:
            raise ValueError(f"Slide {number} has no evidence.")
        if not slide["title"].strip() or not slide["notes"].strip():
            raise ValueError(f"Slide {number} needs a title and speaker notes.")
        for anchor in anchors:
            source = sources[anchor["source"]]
            page = anchor["page"]
            quote = normalized(anchor["quote"])
            if type(page) is not int or not 1 <= page <= len(source["pages"]):
                raise ValueError(f"Slide {number} cites an invalid physical page: {page}")
            if not quote or not anchor["locator"].strip() or quote not in normalized(source["pages"][page - 1]):
                raise ValueError(f"Slide {number} evidence does not resolve: {anchor['locator']}")
        for item in slide.get("values", []):
            index = item["evidence"]
            token = normalized(item["token"])
            if type(index) is not int or not 0 <= index < len(anchors) or not token:
                raise ValueError(f"Slide {number} has an invalid value anchor.")
            pattern = rf"(?<![\w.,+-]){re.escape(token)}(?!\w|[.,]\d)"
            if not re.search(pattern, normalized(anchors[index]["quote"])):
                raise ValueError(f"Slide {number} value is absent from its evidence: {token}")
            visible = " ".join([slide["title"], *slide["body"], slide["notes"]])
            if not re.search(pattern, normalized(visible)):
                raise ValueError(f"Slide {number} declares a value omitted from its text: {token}")
        record = {"slide": number, "claim": slide["title"], "evidence": anchors,
                  "values": slide.get("values", [])}
        if "figure" in slide:
            figure = slide["figure"]
            index = figure["evidence"]
            if type(index) is not int or not 0 <= index < len(anchors):
                raise ValueError(f"Slide {number} figure needs a valid evidence index.")
            record["figure"] = {"path": figure["path"], "evidence": index}
        evidence_map.append(record)
    return {"sources": {key: item["path"] for key, item in sources.items()},
            "slides": evidence_map}


def layouts(presentation):
    for master_no, master in enumerate(presentation.slide_masters):
        for layout_no, layout in enumerate(master.slide_layouts):
            yield master_no, layout_no, layout


def placeholder_ids(layout, types):
    return [p.placeholder_format.idx for p in layout.placeholders
            if p.placeholder_format.type in types]


def inspect(presentation):
    for master, number, layout in layouts(presentation):
        print(f"master={master} layout={number} {layout.name}")
        for p in layout.placeholders:
            print(f"  idx={p.placeholder_format.idx} type={p.placeholder_format.type.name} "
                  f"box_inches={[round(v / 914400, 2) for v in (p.left, p.top, p.width, p.height)]}")


def select_layout(presentation, spec):
    candidates = []
    for master, number, layout in layouts(presentation):
        if ("layout" in spec or "master" in spec) and master != spec.get("master", 0):
            continue
        if "layout" in spec and number != spec["layout"]:
            continue
        titles = placeholder_ids(layout, TITLE)
        bodies = placeholder_ids(layout, BODY)
        if "title_idx" in spec:
            titles = [idx for idx in titles if idx == spec["title_idx"]]
        if "body_idx" in spec:
            bodies = [idx for idx in bodies if idx == spec["body_idx"]]
        if titles and (bodies or not spec["body"]):
            area = max((layout.placeholders.get(idx=idx).width *
                        layout.placeholders.get(idx=idx).height for idx in bodies), default=0)
            body = max(bodies, key=lambda idx: layout.placeholders.get(idx=idx).width *
                       layout.placeholders.get(idx=idx).height, default=None)
            candidates.append((area, layout, titles[0], body))
    if not candidates:
        raise ValueError(f"No compatible placeholders for {spec['title']!r}; inspect the template.")
    _, layout, title, body = max(candidates, key=lambda candidate: candidate[0])
    return layout, title, body


def remove_example_slides(presentation):
    # python-pptx lacks a public delete API. Drop the slide relations only.
    slide_ids = presentation.slides._sldIdLst
    for slide_id in list(slide_ids):
        presentation.part.drop_rel(slide_id.rId)
        slide_ids.remove(slide_id)


def write_text(shape, lines):
    frame = shape.text_frame
    frame.clear()
    for index, line in enumerate(lines):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        paragraph.text = line


def place_figure(presentation, slide, figure, root):
    x, y, w, h = map(Inches, figure["box"])
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > presentation.slide_width or y + h > presentation.slide_height:
        raise ValueError("Figure box lies outside the slide.")
    path = root / figure["path"]
    with Image.open(path) as img:
        width, height = img.size
    factor = min(w / width, h / height)
    fit_w, fit_h = round(width * factor), round(height * factor)
    picture = slide.shapes.add_picture(str(path), x + (w - fit_w) // 2,
                                       y + (h - fit_h) // 2, width=fit_w, height=fit_h)
    picture.name = figure.get("name", "Source figure")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build(plan_path, out):
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    evidence = audit(plan, plan_path.parent)
    template = plan_path.parent / plan["template"] if plan.get("template") else None
    presentation = Presentation(str(template)) if template else Presentation()
    remove_example_slides(presentation)
    for spec in plan["slides"]:
        layout, title_idx, body_idx = select_layout(presentation, spec)
        slide = presentation.slides.add_slide(layout)
        write_text(slide.placeholders[title_idx], [spec["title"]])
        if body_idx is not None:
            write_text(slide.placeholders[body_idx], spec["body"])
        notes = slide.notes_slide.notes_text_frame
        if notes is None:
            raise ValueError("The template has no speaker-note body placeholder.")
        notes.text = spec["notes"]
        if "figure" in spec:
            place_figure(presentation, slide, spec["figure"], plan_path.parent)
    out.mkdir(parents=True, exist_ok=True)
    deck = out / "deck.pptx"
    presentation.save(deck)
    reopened = Presentation(str(deck))
    if len(reopened.slides) != len(plan["slides"]):
        raise ValueError("Saved slide count differs from plan.")
    for spec, slide in zip(plan["slides"], reopened.slides):
        if slide.notes_slide.notes_text_frame.text != spec["notes"]:
            raise ValueError(f"Saved notes differ: {spec['title']}")
    write_json(out / "evidence.json", evidence)
    write_json(out / "build.json", {"status": "built_and_reopened",
        "slide_count": len(reopened.slides), "pptx_sha256": digest(deck),
        "plan_sha256": digest(plan_path), "template_sha256": digest(template) if template else None,
        "python_pptx_version": pptx.__version__, "render_status": "not_run_by_builder",
        "evidence_check": "exact normalized source anchor and declared value token"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect_cmd = sub.add_parser("inspect")
    inspect_cmd.add_argument("template", type=Path)
    build_cmd = sub.add_parser("build")
    build_cmd.add_argument("plan", type=Path)
    build_cmd.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            inspect(Presentation(str(args.template)))
        else:
            build(args.plan, args.out)
    except (AttributeError, OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"Build error: {error}\n")


if __name__ == "__main__":
    main()

