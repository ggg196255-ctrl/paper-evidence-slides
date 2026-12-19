---
name: scientific-export-preflight
description: Export an existing matplotlib make_figure() artwork to required TIFF, PDF, or EPS specifications and measure the real saved file into preflight.json. Use for Bohrium 规范导出与文件检查; do not redesign scientific content or claim compatibility that was not actually tested.
---

# Scientific Export Preflight

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, the full requirements JSON, and the supplied Python artwork script. Work in `/app/work`; final figure, `preflight.json`, and contract-shaped `result.json` belong in `/app/output`. The saved bytes, not matplotlib's interactive preview, determine pass/fail.

## Preserve the artwork and normalize requirements

Hash the input script and requirements. Import the script from its exact path and require a callable `make_figure()` returning a matplotlib `Figure`. Do not edit its data, labels, plotted values, or scientific relationships. Interpret physical size, DPI, format, color mode, compression, font, transparency, minimum line width, and maximum file size exactly as specified; record unknown keys instead of guessing.

Run:

```sh
python /skills/weekly-skill/scripts/export_artwork.py REQUIREMENTS.json ARTWORK.py /app/output
```

The script sets the requested physical canvas before export, applies the declared minimum line width, writes the exact `file_name`, then reopens or parses the actual file. It never treats a DPI header edit or pixel interpolation as recovered native detail.

## Inspect real output

For TIFF, reopen with Pillow and measure signature, pixel dimensions, stored DPI, physical dimensions derived from pixels/DPI, mode, compression, alpha, and byte size. For PDF/EPS, parse the actual page/bounding box and inspect vector/font markers; use installed `pdfinfo`, `pdffonts`, Ghostscript, or renderer when available and record the tool/version. Rasterize once to PNG and visually inspect all four edges, glyphs, axes, legends, and line visibility. A successful parse is not proof that content is unclipped.

`preflight.json` must give every check `required`, `measured`, and `pass`, plus top-level `all_pass`, file SHA-256, tools, warnings, and checks not verifiable in the environment. Never set `pass: true` for a property that was not measured. If an external compatibility test was not run, say `not_tested`; do not claim Photoshop, Illustrator, journal-system, or printer compatibility.

Correct failures at their source and export again. Do not merely rewrite metadata, rename an incompatible file, or relax the requirement. If vector preservation and a raster-only effect conflict, preserve the case requirement, report the conflict, and mark partial.

## Close against the case contract

Confirm the requested filename exists, opens, and hashes stably. Recompute `all_pass` from individual boolean checks. Write `result.json` with the exact `output_contract` fields and types plus `case_id`; point to the figure and preflight report, state actual format/status, sources, uncertainty, and change record. A run is `ok` only when every mandatory check is measured and passes and the visual inspection found no clipping or missing glyphs.


Use Python 3.10+, matplotlib and Pillow. Install pdfplumber and pypdfium2 (or pdftoppm for rendering) for PDF and Ghostscript for EPS. Vector DPI controls rasterization only. PDF line checks cover direct stroked paths in ordinary matplotlib point coordinates. Check transformed content manually. EPS markers alone cannot certify vector preservation. TIFF alpha range must show nonopaque pixels when transparency is required. Inspect their location visually. Unrecognized requests fail closed. Review actual files before completing the case contract.

Run scripts/result.py CASE.json OUTPUT_DIR MAPPING.json. Map the case's exact top-level fields to "$figure", "$report", "$case_id", "$format", "$status" or literal case-specific values. The automatic status is partial until visual review. Add --reviewed only after successful inspection. Confirm nested types and any additional case rules manually.
