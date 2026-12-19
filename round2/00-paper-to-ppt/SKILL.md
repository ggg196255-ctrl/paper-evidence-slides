---
name: paper-evidence-slides
description: Turn an actual research paper or supplied research material plus an optional PPTX template into an editable academic deck with non-redundant speaker notes, page-level verbatim evidence, and rendered previews. Use for 论文转学术 PPT, journal clubs, conference talks, or Harbor cases with /input/case.json; do not use to invent scientific conclusions, polish manuscripts, or design new research figures.
---

# Paper Evidence Slides

Convert continuous research prose into a talk that can be delivered and audited: one page-level claim, the evidence needed to support it, a distinct speaking cue, and an editable layout inherited from the supplied template. Scientific facts always come from the actual case materials.

## Start from the case contract

In Harbor read `/input/case.json`, `/input/task.md`, and `environment/resources.yaml` before any content work. Discover files by content and extension rather than guessed names. Record the case ID, audience, duration, language, exact slide limit, primary and supplementary sources, template/start deck, font or software constraints, and every field/type in `output_contract`.

Work in `/app/work`; write actual final artifacts to `/app/output` early and improve them in place. Never place credentials there. A missing source, unreadable scan, renderer failure, uncertain interpretation, and successful run are different states. Preserve an editable partial deck and describe the concrete limit instead of reporting false success.

Before reading the paper, inventory the actual case. The intake helper flags likely image-only pages, records actual layout counts, and builds PDF-page caption candidates without labeling a candidate as confirmed evidence:

```sh
python /skills/weekly-skill/case_tools.py intake /input /app/work
```

Open `/app/work/intake.json`, confirm the primary source and intended template from the task, and use its `plan_sources` paths if the plan lives in `/app/work`. Read the actual task instructions even if the case also supplies structured hints. For missing extraction, use installed PDF/text/OCR tools; do not invent pages or turn a low-text page into a blank evidence record. When a fallback helper is unavailable, use an equivalent installed authoring route and preserve the artifacts described here.

## Establish the evidence ledger

Extract the entire primary source, not only the abstract. Prefer the installed PDF text tool; `pdftotext -layout -enc UTF-8 SOURCE.pdf /app/work/SOURCE.txt` is an acceptable fallback. Keep one form-feed per physical PDF page. For a scan, OCR the relevant pages, inspect the rendered page, and correct the quoted anchor before relying on it. Give each document a stable source ID; distinguish physical PDF index from printed page label.

For every candidate claim record a short verbatim quote, source ID, 1-based physical page, section, and figure/table/panel when present. A reference-list entry, title, or domain label is not evidence for a result. For a measurement keep value, unit, population, condition, comparator, statistic, and uncertainty definition together. Mark author results, prior work, schematics, demonstrations, and inferred/digitized values as different evidence classes. Do not upgrade association to causation or invent inaccessible data.

## Plan the talk before laying it out

Allocate slides to the requested time and audience. Build a contribution-led sequence rather than mirroring section order: question and gap; study design/comparator; core method; decisive results; interpretation; limitations/boundary; take-away. Cover case-specific requirements explicitly. Each content slide should make one defensible claim in its title and use only the evidence required to explain that claim.

Use `example.json` as the plan interface and `PLAN_SCHEMA.md` for conditional fields. Every slide needs at least one resolving evidence anchor. Put every visible or spoken numeric token in `values` with the original printable token and its zero-based evidence index; use `numeric_exemptions` only for non-scientific identifiers such as an audience-specified year, with a reason. Notes must add explanation, qualification, transition, or an anticipated question rather than repeat bullets. Record unresolved scientific interpretation in `uncertainty` and the plan-level `uncertainties` list.

## Respect the supplied template

Run:

```sh
python /skills/weekly-skill/pipeline.py inspect TEMPLATE.pptx
python /skills/weekly-skill/pipeline.py audit /app/work/plan.json
```

Use the prescribed master, layout, and placeholder IDs when the case specifies them. Otherwise choose a compatible inherited layout. Do not replace the theme, master, footer, or slide size. Use the case font and minimum sizes. On a template with a suitable visual placeholder, set `figure.placeholder_idx` to use its inherited geometry; use a manual box only when the layout allows it. Set `title_font_pt` or `body_font_pt` only if needed to satisfy an explicit case requirement, and never below its minimum. When the task names a starting deck to edit in place, use it as `template` and `deck_mode: "edit"` for a same-slide-count edit; the helper edits the existing title/body/notes while retaining other shapes. For add/reorder cases, edit a copy of the starting deck with the provided authoring tool and verify the relevant native parts rather than silently treating it as a new template. Prefer native editable text, tables, charts, and simple diagrams. If complete chart data are unavailable, crop the original paper figure from a rendered PDF page; retain axes, legends, units, and panel labels, map it to an evidence anchor, and inspect the crop. Label a drawing as schematic and a digitized value as estimated.

The helper handles editable titles/body text, notes, figures, evidence checks, and template-critical XML checks. If the case needs richer native charts/tables, extend the saved deck with an installed authoring tool, save the script or change record, and rerun verification. Never shrink text below the stated minimum to hide overflow.

Build with:

```sh
python /skills/weekly-skill/pipeline.py build /app/work/plan.json /app/output
```

When a gate fails, correct the exact slide and rerun immediately. Keep remaining independently supported slides useful: simplify the failing claim, use a legitimate lower-density compatible layout, or retain the required section with a clearly labelled uncertainty. Never weaken an evidence gate just to emit a deck. Reserve a render/edit iteration within the time budget, and keep the first valid editable artifact before improving it.

## Render, inspect, and finalize

Use the case-provided office renderer to export the real PPTX to `/app/output/deck.pdf`, then the PDF renderer to make `/app/output/slide-1.png`, `slide-2.png`, and so on. If direct LibreOffice is available, a typical route is:

```sh
soffice -env:UserInstallation=file:///app/work/lo-profile --headless --convert-to pdf --outdir /app/output /app/output/deck.pptx
pdftoppm -r 144 -png /app/output/deck.pdf /app/output/slide
```

Inspect a montage and every slide at readable size. Check title/body clipping, figures and labels, font substitution, footer/master preservation, contrast, page count, and whether each page can be explained in the time budget. Read the saved speaker notes. A successful technical check proves structure and traceability, not scientific correctness; compare every decisive claim to its full source context.

After any correction, rerender and inspect again. Record the actual renderer and run the mechanical PDF/page/image checks, adding `--reviewed` only after actually looking at all pages. A stale or uninspected preview does not mark the result verified.

```sh
python /skills/weekly-skill/case_tools.py render-record /app/output --renderer "LibreOffice (actual version)" --reviewed
python /skills/weekly-skill/pipeline.py verify /app/work/plan.json /app/output
python /skills/weekly-skill/pipeline.py result /input/case.json /app/work/plan.json /app/output
```

`result.json` must contain `case_id` and every exact output-contract field with the requested type. Inspect the generated mapping against the actual contract. The helper supports schema objects, typed field lists, and illustrative mappings, but does not guess case-specific enums or object-array records. Fill such fields from the actual evidence/change records, verify every referenced path exists, and retain honest limits. Verify semantics and types before handoff. Return paths to the editable deck, evidence map, PDF/PNG previews, build/verification records, sources, status, uncertainties, and change record as the contract permits. If a faithful renderer is unavailable, keep `status` partial and say so. Do not ship official answers, hidden cases, fabricated benchmarks, or precomputed formal outputs inside this Skill.

