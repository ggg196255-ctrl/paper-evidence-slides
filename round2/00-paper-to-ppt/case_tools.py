from __future__ import annotations
import argparse, json, re, shutil, subprocess, zipfile
from pathlib import Path

def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def tool(*names):
    return next((shutil.which(x) for x in names if shutil.which(x)), None)

def template_info(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        return dict(slides=sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n)) for n in names),
                    masters=sum(bool(re.fullmatch(r"ppt/slideMasters/slideMaster\d+\.xml", n)) for n in names),
                    layouts=sum(bool(re.fullmatch(r"ppt/slideLayouts/slideLayout\d+\.xml", n)) for n in names))

def stage(input_dir, work):
    work.mkdir(parents=True, exist_ok=True)
    sources = work / "source-text"
    sources.mkdir(exist_ok=True)
    case = json.loads((input_dir / "case.json").read_text(encoding="utf-8-sig"))
    ptxt = tool("pdftotext")
    inventory, extracted = [], {}
    for path in sorted(input_dir.rglob("*")):
        if not path.is_file() or path.name == "case.json":
            continue
        rel = path.relative_to(input_dir).as_posix()
        row = {"file": rel, "suffix": path.suffix.lower(), "size": path.stat().st_size}
        try:
            if row["suffix"] == ".pptx":
                row.update(template_info(path))
            if row["suffix"] == ".pdf" and ptxt:
                target = sources / f"source-{len(inventory)+1:03d}.txt"
                p = subprocess.run([ptxt, "-layout", "-enc", "UTF-8", str(path), str(target)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=70)
                if p.returncode == 0 and target.is_file():
                    pages = target.read_text(encoding="utf-8").split("\f")
                    if pages[-1] == "":
                        pages.pop()
                    row["pages"] = len(pages)
                    row["needs_scan_review"] = [i for i, page in enumerate(pages, 1) if len(re.sub(r"\s", "", page)) < 40]
                    row["captions"] = [
                        {"page": i, "line": line.strip()[:180]}
                        for i, page in enumerate(pages, 1)
                        for line in page.splitlines()
                        if re.match(r"^\s*(?:fig(?:ure)?[.\s]+|table\s+|图\s*|表\s*)[A-Z]?\d", line, re.I)
                    ][:120]
                    row["extracted_text"] = target.relative_to(work).as_posix()
                    extracted[f"source-{len(inventory)+1:03d}"] = row["extracted_text"]
                else:
                    row["extract_error"] = p.stderr.decode("utf-8", errors="replace").strip()[:300]
            elif row["suffix"] == ".pdf":
                row["extract_error"] = "pdftotext is unavailable; use case-provided extractor or OCR"
        except (OSError, ValueError, subprocess.TimeoutExpired, zipfile.BadZipFile) as exc:
            row["error"] = str(exc)
        inventory.append(row)
    result = dict(case_id=case.get("case_id", case.get("id")), output_contract=case.get("output_contract"),
                  inventory=inventory, plan_sources=extracted)
    write(work / "intake.json", result)
    return result

def render_record(out, deck, pdf, pngs, renderer, inspected):
    from PIL import Image
    if not deck.is_file() or not pdf.is_file() or not renderer.strip():
        raise ValueError("Rendered QA needs the actual deck, PDF, and named renderer.")
    if pdf.open("rb").read(5) != b"%PDF-":
        raise ValueError("Export does not contain a PDF header.")
    if any(p.parent.resolve() != out.resolve() for p in [deck, pdf, *pngs]):
        raise ValueError("Render artifacts must be in the final output directory.")
    from pptx import Presentation
    n = len(Presentation(str(deck)).slides)
    pdfinfo = tool("pdfinfo")
    observed_pdf_pages = None
    if pdfinfo:
        answer = subprocess.check_output([pdfinfo, str(pdf)], text=True, errors="replace", timeout=30)
        page_line = re.search(r"(?m)^Pages:\s+(\d+)", answer)
        if page_line is None or int(page_line[1]) != n:
            raise ValueError("PDF page count differs from saved PowerPoint.")
        observed_pdf_pages = int(page_line[1])
    else:
        try:
            import fitz
            with fitz.open(pdf) as doc:
                observed_pdf_pages = len(doc)
        except ImportError:
            pass
        if observed_pdf_pages != n:
            raise ValueError("Cannot confirm PDF page count; use pdfinfo or PyMuPDF.")
    by_index = {}
    for path in pngs:
        page = re.fullmatch(r"slide-(\d+)\.png", path.name)
        if not page or int(page[1]) in by_index:
            raise ValueError(f"Invalid or duplicate slide index: {path.name}")
        with Image.open(path) as image:
            image.load()
            if image.format != "PNG" or min(image.size) < 200:
                raise ValueError(f"Invalid slide preview: {path.name}")
            if all(lo == hi for lo, hi in image.convert("RGB").getextrema()):
                raise ValueError(f"Uniform slide preview: {path.name}")
            by_index[int(page[1])] = {"file": path.name, "width": image.width, "height": image.height}
    if sorted(by_index) != list(range(1, n + 1)):
        raise ValueError("Slide PNGs must cover each page exactly once.")
    from pipeline import digest
    record = {"renderer": renderer, "pptx": deck.name, "pptx_digest": digest(deck),
              "pdf": pdf.name, "pdf_digest": digest(pdf), "pdf_pages": observed_pdf_pages,
              "visual_review_reported": bool(inspected),
              "pages": [dict(by_index[i], digest=digest(out / by_index[i]["file"])) for i in sorted(by_index)]}
    write(out / "render-record.json", record)
    return record

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("intake")
    p.add_argument("input", type=Path); p.add_argument("work", type=Path)
    p = sub.add_parser("render-record")
    p.add_argument("out", type=Path); p.add_argument("--deck", default="deck.pptx")
    p.add_argument("--pdf", default="deck.pdf"); p.add_argument("--renderer", required=True)
    p.add_argument("--reviewed", action="store_true", help="Explicit attestation after visually inspecting every slide")
    args = cli.parse_args()
    if args.cmd == "intake":
        value = stage(args.input, args.work)
    else:
        value = render_record(args.out, args.out / args.deck, args.out / args.pdf,
                              list(args.out.glob("slide-*.png")), args.renderer, args.reviewed)
    print(json.dumps(value, ensure_ascii=True, indent=2))

if __name__ == "__main__":
    main()
