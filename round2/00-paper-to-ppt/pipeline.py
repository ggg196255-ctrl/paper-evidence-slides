"""Build and verify an editable, evidence-mapped academic presentation.

The model authors the scientific plan. This helper owns deterministic checks,
template-preserving PPTX construction, artifact records, and contract-shaped
result.json emission. It never invents paper content.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import unicodedata
import zipfile
from pathlib import Path

import pptx
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER as PH
from pptx.util import Inches


TITLE = {PH.TITLE, PH.CENTER_TITLE, PH.VERTICAL_TITLE}
BODY = {PH.BODY, PH.OBJECT, PH.SUBTITLE, PH.VERTICAL_BODY}
CRITICAL_PREFIXES = ("ppt/theme/", "ppt/slideMasters/", "ppt/slideLayouts/")
NUMBER = re.compile(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?:\s?(?:%|[A-Za-z\u00b5\u03bc\u00b0][\w/\u00b7^\u2212-]*))?")


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", str(value)).split())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def exact_token(token, text):
    # A prefix is not evidence: 0.4 must not pass against 0.42, or mm against mm2.
    return bool(re.search(r"(?<![\w.])" + re.escape(token) + r"(?!\w|\.\d|[·/^])",
                          normalized(text)))


def text_units(value):
    text = normalized(value).lower()
    words = re.findall(r"[a-z0-9]+(?:[._/-][a-z0-9]+)*", text)
    cjk = "".join(re.findall(r"[\u3400-\u9fff]", text))
    return set(words + [cjk[i:i + 2] for i in range(max(0, len(cjk) - 1))])


def overlap(left, right):
    a, b = text_units(left), text_units(right)
    return len(a & b) / len(a | b) if a and b else 0.0


def source_pages(plan, root):
    sources = {}
    for source_id, relative in plan.get("sources", {}).items():
        file = (root / relative).resolve()
        if not file.is_file():
            raise ValueError(f"Missing extracted source text: {relative}")
        pages = file.read_text(encoding="utf-8-sig").split("\f")
        sources[source_id] = {"path": str(file), "pages": pages, "sha256": digest(file)}
    if not sources:
        raise ValueError("The plan has no extracted sources.")
    return sources


def body_text(slide):
    return [normalized(item.get("text", "")) if isinstance(item, dict) else normalized(item)
            for item in slide.get("body", [])]


def audit(plan, root):
    """Resolve evidence and enforce the non-negotiable scientific gates."""
    sources = source_pages(plan, root)
    slides = plan.get("slides", [])
    if not slides:
        raise ValueError("The plan contains no slides.")
    constraints = plan.get("constraints", {})
    if constraints.get("exact_slides") is not None and len(slides) != constraints["exact_slides"]:
        raise ValueError(f"Expected exactly {constraints['exact_slides']} slides, got {len(slides)}.")
    if len(slides) < constraints.get("min_slides", 1):
        raise ValueError("Slide count is below the case minimum.")
    if len(slides) > constraints.get("max_slides", 10**6):
        raise ValueError("Slide count exceeds the case maximum.")

    maximum_bullets = constraints.get("max_bullets_per_slide", 6)
    maximum_overlap = constraints.get("max_notes_body_overlap", 0.72)
    records, overlaps = [], []
    page_texts, value_groups = {}, {}
    for number, slide in enumerate(slides, 1):
        title = normalized(slide.get("title", ""))
        notes = normalized(slide.get("notes", ""))
        body = body_text(slide)
        anchors = slide.get("evidence", [])
        if not title or not notes:
            raise ValueError(f"Slide {number} needs a title and non-empty speaker notes.")
        if not anchors:
            raise ValueError(f"Slide {number} has no evidence.")
        if len(body) > maximum_bullets:
            raise ValueError(f"Slide {number} has {len(body)} body items; maximum is {maximum_bullets}.")

        score = overlap(" ".join(body), notes)
        overlaps.append(round(score, 4))
        if score > maximum_overlap:
            raise ValueError(f"Slide {number} notes repeat the body (overlap {score:.2f} > {maximum_overlap:.2f}).")

        anchor_keys = []
        for anchor in anchors:
            source_id = anchor.get("source")
            if source_id not in sources:
                raise ValueError(f"Slide {number} cites unknown source {source_id!r}.")
            page = anchor.get("page")
            quote = normalized(anchor.get("quote", ""))
            locator = normalized(anchor.get("locator", ""))
            pages = sources[source_id]["pages"]
            if type(page) is not int or not 1 <= page <= len(pages):
                raise ValueError(f"Slide {number} cites invalid physical page {page!r}.")
            page_key = (source_id, page)
            if page_key not in page_texts:
                page_texts[page_key] = normalized(pages[page - 1])
            if not quote or not locator or quote not in page_texts[page_key]:
                raise ValueError(f"Slide {number} evidence does not resolve: {locator or '<missing locator>'}")
            anchor_keys.append((source_id, page, quote))

        declared = []
        for item in slide.get("values", []):
            index = item.get("evidence")
            token = normalized(item.get("token", ""))
            if type(index) is not int or not 0 <= index < len(anchors) or not token:
                raise ValueError(f"Slide {number} has an invalid value anchor.")
            value_groups.setdefault(anchor_keys[index], {})[token] = number
            declared.append(token)

        exemptions = []
        for item in slide.get("numeric_exemptions", []):
            if not isinstance(item, dict) or not normalized(item.get("token", "")) or not normalized(item.get("reason", "")):
                raise ValueError(f"Slide {number} has an invalid numeric exemption.")
            exemptions.append(normalized(item["token"]))

        visible = normalized(" ".join([title, *body, notes]))
        for match in NUMBER.finditer(visible):
            token = normalized(match.group(0))
            if not any(token == item or exact_token(token, item) for item in declared + exemptions):
                raise ValueError(f"Slide {number} has an undeclared numeric token: {token}")
        for token in declared:
            if not exact_token(token, visible):
                raise ValueError(f"Slide {number} declares a value omitted from visible text/notes: {token}")

        record = {
            "slide": number,
            "role": slide.get("role", "content"),
            "claim": title,
            "evidence": anchors,
            "values": slide.get("values", []),
            "numeric_exemptions": slide.get("numeric_exemptions", []),
            "notes_body_overlap": round(score, 4),
            "uncertainty": slide.get("uncertainty"),
        }
        if "figure" in slide:
            figure = slide["figure"]
            index = figure.get("evidence")
            if type(index) is not int or not 0 <= index < len(anchors):
                raise ValueError(f"Slide {number} figure needs a valid evidence index.")
            figure_path = (root / figure.get("path", "")).resolve()
            if not figure_path.is_file():
                raise ValueError(f"Slide {number} figure is missing: {figure.get('path')}")
            record["figure"] = {"path": str(figure_path), "sha256": digest(figure_path), "evidence": index}
        records.append(record)

    for (source_id, page, quote), values in value_groups.items():
        text = page_texts[source_id, page]
        # Same boundaries as exact_token. Only the consumed characters must fit
        # the quote: an endpos would hide the real suffix from the lookahead.
        patterns = [re.compile(r"(?<![\w.])" + re.escape(token) + r"(?!\w|\.\d|[·/^])")
                    for token in values]
        start = text.find(quote)
        while start != -1:
            stop = start + len(quote)
            if all((match := pattern.search(text, start)) and match.end() <= stop
                   for pattern in patterns):
                break
            start = text.find(quote, start + 1)  # Include overlapping occurrences.
        else:
            raise ValueError(f"No single quote occurrence supports all values on "
                             f"{source_id!r} page {page} (value: slide): {values}")

    return {
        "status": "evidence_resolved",
        "sources": {key: {"path": item["path"], "sha256": item["sha256"],
                           "physical_pages": len(item["pages"])} for key, item in sources.items()},
        "slides": records,
        "metrics": {
            "slide_count": len(slides),
            "evidence_anchor_count": sum(len(record["evidence"]) for record in records),
            "declared_value_count": sum(len(record["values"]) for record in records),
            "maximum_notes_body_overlap": max(overlaps, default=0),
        },
    }


def layouts(presentation):
    for master_no, master in enumerate(presentation.slide_masters):
        for layout_no, layout in enumerate(master.slide_layouts):
            yield master_no, layout_no, layout


def placeholder_ids(layout, types):
    return [p.placeholder_format.idx for p in layout.placeholders
            if p.placeholder_format.type in types]


def inspect(presentation):
    return [{
        "master": master,
        "layout": number,
        "name": layout.name,
        "placeholders": [{
            "idx": p.placeholder_format.idx,
            "type": p.placeholder_format.type.name,
            "box_inches": [round(v / 914400, 3) for v in (p.left, p.top, p.width, p.height)],
        } for p in layout.placeholders],
    } for master, number, layout in layouts(presentation)]


def select_layout(presentation, spec):
    candidates = []
    for master, number, layout in layouts(presentation):
        if "master" in spec and master != spec["master"]:
            continue
        if "layout" in spec and number != spec["layout"]:
            continue
        titles = placeholder_ids(layout, TITLE)
        bodies = placeholder_ids(layout, BODY)
        if "title_idx" in spec:
            titles = [idx for idx in titles if idx == spec["title_idx"]]
        if "body_idx" in spec:
            bodies = [idx for idx in bodies if idx == spec["body_idx"]]
        if titles and (bodies or not body_text(spec)):
            body = max(bodies, key=lambda idx: layout.placeholders.get(idx=idx).width *
                       layout.placeholders.get(idx=idx).height, default=None)
            area = (layout.placeholders.get(idx=body).width * layout.placeholders.get(idx=body).height
                    if body is not None else 0)
            candidates.append((area, layout, titles[0], body, master, number))
    if not candidates:
        raise ValueError(f"No compatible template placeholders for {spec.get('title')!r}; run inspect.")
    return max(candidates, key=lambda item: item[0])[1:]


def remove_example_slides(presentation):
    slide_ids = presentation.slides._sldIdLst
    for slide_id in list(slide_ids):
        presentation.part.drop_rel(slide_id.rId)
        slide_ids.remove(slide_id)


def write_text(shape, lines, font_pt=None):
    frame = shape.text_frame
    frame.clear()
    for index, item in enumerate(lines):
        paragraph = frame.add_paragraph() if index else frame.paragraphs[0]
        if isinstance(item, dict):
            paragraph.text = str(item.get("text", ""))
            paragraph.level = int(item.get("level", 0))
        else:
            paragraph.text = str(item)
        if font_pt is not None:
            from pptx.util import Pt
            paragraph.font.size = Pt(float(font_pt))


def place_figure(presentation, slide, figure, root):
    if "placeholder_idx" in figure:
        slot = slide.placeholders[figure["placeholder_idx"]]
        x, y, w, h = slot.left, slot.top, slot.width, slot.height
    else:
        if "box" not in figure or len(figure["box"]) != 4:
            raise ValueError("A figure needs template placeholder_idx or box in inches.")
        x, y, w, h = map(Inches, figure["box"])
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > presentation.slide_width or y + h > presentation.slide_height:
        raise ValueError("Figure box lies outside the slide.")
    path = (root / figure["path"]).resolve()
    with Image.open(path) as img:
        width, height = img.size
    factor = min(w / width, h / height)
    fit_w, fit_h = round(width * factor), round(height * factor)
    picture = slide.shapes.add_picture(str(path), x + (w - fit_w) // 2,
                                       y + (h - fit_h) // 2, width=fit_w, height=fit_h)
    picture.name = figure.get("name", "Source figure")


def critical_parts(path):
    if not path:
        return {}
    with zipfile.ZipFile(path) as archive:
        return {name: hashlib.sha256(archive.read(name)).hexdigest()
                for name in archive.namelist() if name.startswith(CRITICAL_PREFIXES)}


def build(plan_path, out):
    plan_path, out = Path(plan_path), Path(out)
    plan = load_json(plan_path)
    evidence = audit(plan, plan_path.parent)
    template = (plan_path.parent / plan["template"]).resolve() if plan.get("template") else None
    presentation = Presentation(str(template)) if template else Presentation()
    before = critical_parts(template)
    mode = plan.get("deck_mode", "new")
    if mode not in {"new", "edit"}:
        raise ValueError("deck_mode must be new or edit.")
    if mode == "new":
        remove_example_slides(presentation)
    elif not template or len(presentation.slides) != len(plan["slides"]):
        raise ValueError("Edit mode needs a start deck and a plan for each existing slide.")
    selected = []
    for i, spec in enumerate(plan["slides"]):
        if mode == "edit":
            slide = presentation.slides[i]
            actual = slide.slide_layout
            master_no, layout_no, layout = next(x for x in layouts(presentation) if x[2].part is actual.part)
            if spec.get("master", master_no) != master_no or spec.get("layout", layout_no) != layout_no:
                raise ValueError(f"Edit slide {i+1} does not match the requested layout.")
            title_slots = [p.placeholder_format.idx for p in slide.placeholders if p.placeholder_format.type in TITLE]
            body_slots = [p.placeholder_format.idx for p in slide.placeholders if p.placeholder_format.type in BODY]
            title_idx = spec.get("title_idx", next(iter(title_slots), None))
            body_idx = spec.get("body_idx", next(iter(body_slots), None))
            if title_idx is None or (body_idx is None and body_text(spec)):
                raise ValueError(f"Existing slide {i+1} has no suitable authoring placeholders.")
        else:
            layout, title_idx, body_idx, master_no, layout_no = select_layout(presentation, spec)
            slide = presentation.slides.add_slide(layout)
        minimum = plan.get("constraints", {}).get("min_font_pt")
        for key in ("title_font_pt", "body_font_pt"):
            if minimum is not None and spec.get(key) is not None and float(spec[key]) < minimum:
                raise ValueError(f"Slide {i+1} font is below the case minimum.")
        write_text(slide.placeholders[title_idx], [spec["title"]], spec.get("title_font_pt"))
        if body_idx is not None:
            write_text(slide.placeholders[body_idx], spec.get("body", []), spec.get("body_font_pt"))
        notes = slide.notes_slide.notes_text_frame
        if notes is None:
            raise ValueError("The selected template has no speaker-note body placeholder.")
        notes.text = spec["notes"]
        if "figure" in spec:
            place_figure(presentation, slide, spec["figure"], plan_path.parent)
        selected.append({"master": master_no, "layout": layout_no, "layout_name": layout.name,
                         "title_idx": title_idx, "body_idx": body_idx})

    out.mkdir(parents=True, exist_ok=True)
    deck = out / plan.get("output_name", "deck.pptx")
    presentation.save(deck)
    after = critical_parts(deck)
    changed = sorted(name for name, value in before.items() if after.get(name) != value)
    if template and changed:
        raise ValueError(f"Template master/theme/layout parts changed: {changed[:5]}")

    reopened = Presentation(str(deck))
    if len(reopened.slides) != len(plan["slides"]):
        raise ValueError("Saved slide count differs from plan.")
    for spec, slide in zip(plan["slides"], reopened.slides):
        if normalized(slide.notes_slide.notes_text_frame.text) != normalized(spec["notes"]):
            raise ValueError(f"Saved notes differ: {spec['title']}")

    write_json(out / "evidence.json", evidence)
    shutil.copyfile(plan_path, out / "plan.json")
    write_json(out / "build.json", {
        "status": "built_reopened_and_verified",
        "slide_count": len(reopened.slides),
        "pptx": deck.name,
        "pptx_sha256": digest(deck),
        "plan_sha256": digest(plan_path),
        "template_sha256": digest(template) if template else None,
        "template_critical_parts_preserved": not changed if template else None,
        "selected_layouts": selected,
        "python_pptx_version": pptx.__version__,
        "render_status": "not_run",
        "evidence_check": "exact normalized source anchor; declared numeric token; notes/body separation",
    })
    return deck


def verify(plan_path, out):
    plan_path, out = Path(plan_path), Path(out)
    plan = load_json(plan_path)
    evidence = audit(plan, plan_path.parent)
    deck = out / plan.get("output_name", "deck.pptx")
    if not deck.is_file():
        raise ValueError(f"Missing deck: {deck}")
    presentation = Presentation(str(deck))
    if len(presentation.slides) != len(plan["slides"]):
        raise ValueError("Deck slide count differs from plan.")
    for number, (spec, slide) in enumerate(zip(plan["slides"], presentation.slides), 1):
        if normalized(slide.shapes.title.text if slide.shapes.title else "") != normalized(spec["title"]):
            raise ValueError(f"Slide {number} title differs after save.")
        if normalized(slide.notes_slide.notes_text_frame.text) != normalized(spec["notes"]):
            raise ValueError(f"Slide {number} notes differ after save.")
    template = (plan_path.parent / plan["template"]).resolve() if plan.get("template") else None
    deck_parts = critical_parts(deck)
    changed = sorted(name for name, value in critical_parts(template).items() if deck_parts.get(name) != value)
    if changed:
        raise ValueError(f"Template critical parts changed: {changed[:5]}")
    pdf = out / (deck.stem + ".pdf")
    previews = sorted(out.glob("slide-*.png"))
    render_record = out / "render-record.json"
    render = load_json(render_record) if render_record.is_file() else {}
    saved_pages = {x.get("file"): x.get("digest") for x in render.get("pages", [])}
    verified = bool(pdf.is_file() and len(previews) == len(plan["slides"]) and
                    render.get("visual_review_reported") is True and
                    render.get("pdf_pages") == len(plan["slides"]) and
                    render.get("pptx_digest") == digest(deck) and
                    render.get("pdf_digest") == digest(pdf) and
                    len(saved_pages) == len(previews) and
                    all(saved_pages.get(f.name) == digest(f) for f in previews))
    report = {
        "status": "verified" if verified else "partial_renderer_not_verified",
        "deck": str(deck),
        "slide_count": len(presentation.slides),
        "evidence_metrics": evidence["metrics"],
        "template_critical_parts_preserved": not changed if template else None,
        "rendered_pdf": str(pdf) if pdf.is_file() else None,
        "preview_count": len(previews),
        "uncertainties": plan.get("uncertainties", []),
    }
    write_json(out / "verification.json", report)
    return report


def semantic_value(key, expected, base):
    name = normalized(key).lower().replace("-", "_")
    if ("case" in name and "id" in name) or name == "id":
        value = base["case_id"]
    elif "status" in name or "state" in name:
        value = base["status"]
    elif "pdf" in name:
        value = base["rendered_pdf"]
    elif any(token in name for token in ("preview", "png", "image")):
        value = base["previews"]
    elif "count" in name and ("page" in name or "slide" in name):
        value = base["slide_count"]
    elif any(token in name for token in ("ppt", "presentation", "deck", "editable")):
        value = base["presentation"]
    elif any(token in name for token in ("evidence", "source", "citation", "locator")):
        value = base["evidence"]
    elif any(token in name for token in ("uncertain", "limitation", "warning")):
        value = base["uncertainties"]
    elif any(token in name for token in ("change", "version", "build", "audit", "validation")):
        value = base["records"]
    elif any(token in name for token in ("artifact", "file", "output")):
        value = base["artifacts"]
    elif any(token in name for token in ("summary", "result", "message")):
        value = base["summary"]
    else:
        value = None
    if isinstance(expected, list):
        return value if isinstance(value, list) else ([] if value is None else [value])
    if isinstance(expected, bool):
        return bool(value)
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return value if isinstance(value, (int, float)) else None
    if isinstance(expected, dict):
        return {child: semantic_value(child, exemplar, base) for child, exemplar in expected.items()}
    if isinstance(value, list):
        return "; ".join(str(item) for item in value)
    return value


def schema_value(key, schema, base):
    if not isinstance(schema, dict):
        return semantic_value(key, schema, base)
    if "const" in schema:
        return schema["const"]
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((v for v in kind if v != "null"), None)
    if kind == "object" or "properties" in schema:
        return {k: schema_value(k, v, base) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        val = semantic_value(key, [], base)
        # Unknown structured arrays are manual: a file path isn't an object.
        return [] if schema.get("items", {}).get("type") == "object" else val
    value = semantic_value(key, {"integer": 0, "number": 0.0, "boolean": False}.get(kind, ""), base)
    if "enum" in schema and value not in schema["enum"]:
        return None
    return value


def contract_object(contract, base):
    if not contract:
        return dict(base)
    if isinstance(contract, dict) and contract.get("type") == "object" and isinstance(contract.get("properties"), dict):
        result = {}
        for key, schema in contract["properties"].items():
            result[key] = schema_value(key, schema, base)
        return result
    fields = contract.get("fields") if isinstance(contract, dict) else contract
    if isinstance(fields, list) and all(isinstance(item, dict) and ("name" in item or "key" in item) for item in fields):
        result = {}
        for item in fields:
            key = item.get("name", item.get("key"))
            kind = normalized(item.get("type", "string")).lower()
            aliases = {"list": "array", "dict": "object", "str": "string", "int": "integer", "float": "number", "bool": "boolean"}
            result[key] = schema_value(key, dict(item, type=aliases.get(kind, kind)), base)
        return result
    if isinstance(contract, dict):
        return {key: semantic_value(key, expected, base) for key, expected in contract.items()}
    return dict(base)


def result(case_path, plan_path, out):
    case_path, plan_path, out = Path(case_path), Path(plan_path), Path(out)
    case, plan = load_json(case_path), load_json(plan_path)
    verification = verify(plan_path, out)
    deck = out / plan.get("output_name", "deck.pptx")
    pdf = out / (deck.stem + ".pdf")
    previews = [str(path) for path in sorted(out.glob("slide-*.png"))]
    uncertainties = list(plan.get("uncertainties", []))
    if verification["status"] != "verified":
        uncertainties.append("Faithful external renderer output was not available or was not inspected.")
    status = "ok" if verification["status"] == "verified" and not uncertainties else "partial"
    base = {
        "case_id": case.get("case_id", case.get("id", plan.get("case_id", "unknown"))),
        "slide_count": verification["slide_count"],
        "status": status,
        "summary": "Editable evidence-mapped academic presentation built from the actual supplied sources.",
        "presentation": str(deck),
        "rendered_pdf": str(pdf) if pdf.is_file() else None,
        "previews": previews,
        "evidence": str(out / "evidence.json"),
        "records": [str(out / name) for name in ("plan.json", "build.json", "verification.json", "render-record.json") if (out / name).is_file()],
        "artifacts": [str(path) for path in sorted(out.iterdir()) if path.is_file()],
        "uncertainties": uncertainties,
    }
    shaped = contract_object(case.get("output_contract"), base)
    shaped["case_id"] = base["case_id"]
    if "status" not in shaped:
        shaped["status"] = status
    write_json(out / "result.json", shaped)
    return shaped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect_cmd = sub.add_parser("inspect")
    inspect_cmd.add_argument("template", type=Path)
    audit_cmd = sub.add_parser("audit")
    audit_cmd.add_argument("plan", type=Path)
    build_cmd = sub.add_parser("build")
    build_cmd.add_argument("plan", type=Path)
    build_cmd.add_argument("out", type=Path)
    verify_cmd = sub.add_parser("verify")
    verify_cmd.add_argument("plan", type=Path)
    verify_cmd.add_argument("out", type=Path)
    result_cmd = sub.add_parser("result")
    result_cmd.add_argument("case", type=Path)
    result_cmd.add_argument("plan", type=Path)
    result_cmd.add_argument("out", type=Path)
    final_cmd = sub.add_parser("finalize")
    final_cmd.add_argument("case", type=Path)
    final_cmd.add_argument("plan", type=Path)
    final_cmd.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            print(json.dumps(inspect(Presentation(str(args.template))), ensure_ascii=False, indent=2))
        elif args.command == "audit":
            print(json.dumps(audit(load_json(args.plan), args.plan.parent), ensure_ascii=False, indent=2))
        elif args.command == "build":
            build(args.plan, args.out)
        elif args.command == "verify":
            print(json.dumps(verify(args.plan, args.out), ensure_ascii=False, indent=2))
        elif args.command == "result":
            result(args.case, args.plan, args.out)
        else:
            build(args.plan, args.out)
            result(args.case, args.plan, args.out)
    except (AttributeError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, zipfile.BadZipFile) as error:
        parser.exit(2, f"Build error: {error}\n")


if __name__ == "__main__":
    main()
