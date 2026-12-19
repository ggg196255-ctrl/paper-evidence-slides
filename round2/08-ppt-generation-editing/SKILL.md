---
name: academic-deck-generation-editing
description: Generate a new or revise an existing editable academic PPTX from actual research sources, with page-level evidence, native speaker notes, localized change records, and real PDF/PNG render checks. Use for 学术 PPT 生成与编辑; do not invent scientific conclusions or flatten editable evidence into screenshots.
---

# Academic Deck Generation and Editing

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, every source, the actual template, and the starting deck when supplied. Capture audience, duration, language, exact slide count, software/font constraints, edit scope, mandatory page types, and every `output_contract` field. Work in `/app/work`; final artifacts belong under `/app/output`.

Initialize the exact output contract first: `python /skills/weekly-skill/scripts/result_guard.py init`.

## Establish the scientific and edit baselines

Extract the full paper with physical-page boundaries. Build an evidence ledger containing source ID, physical page, section/figure/table/panel, a short verbatim anchor, claim class, numbers with units/conditions, and uncertainty. Do not use an abstract or reference-list entry as evidence for a result.

For an edit, inventory the starting deck before touching it: slide IDs/order, master/layout per slide, titles, notes, native charts/tables, media hashes, manual text, fonts, and footer. Define a page-level change budget from the case request. Preserve out-of-scope slides and manual edits byte-for-byte where the format permits; never rebuild the entire deck to make a one-slide correction. Save to a new output file rather than overwriting the source.

## Plan one claim per page

Write `/app/work/deck_plan.json` following `references/DECK_CONTRACT.md`. Allocate time before content. Use contribution-led order: question/gap, study design, method, decisive evidence, limitations, take-away. Titles state a defensible finding when supported. Each quantitative token carries value, unit, population/condition, statistic, and evidence index. Notes add explanation, qualification, transition, or anticipated Q&A rather than repeat the body.

Map every page to an existing template master/layout and placeholder IDs. For edits, map requested operations to stable slide/shape identifiers and record before/after text or data. Use native editable text, shapes, charts, tables, and equations when complete backing data exist. Use the original paper figure only when values are unavailable; crop from a rendered source page while retaining axes, legend, units, and panel labels.

## Author and render

Use the installed presentation authoring tool or `python-pptx` 1.0.2 as available. Keep the real template theme, slide size, master, layouts, placeholders, footer, and notes. Do not solve overflow by shrinking below the case minimum; shorten supported copy, change to a compatible inherited layout, or split a page within the page limit. Keep figure aspect ratio.

Export the saved PPTX through the provided Office renderer to PDF, then render every PDF page to PNG. Inspect a montage and each page at readable size. Verify titles, last lines, glyphs, axes/legends, notes, layout inheritance, and page count. Run:

```sh
python /skills/weekly-skill/scripts/deck_preflight.py /app/output/deck.pptx /app/output/preflight.json \
  --template TEMPLATE.pptx --pdf /app/output/deck.pdf --previews '/app/output/slide-*.png'
```

Repair failures, rerender, and rerun. Technical checks do not certify scientific correctness; compare every decisive claim to its full source context.

## Deliver and report honestly

Deliver the editable deck, PDF, one PNG per slide, evidence ledger, deck plan, change log, and preflight report. For an edit, the change log names slide/shape, requested change, before/after, evidence, and reason; also list untouched slides. Write `result.json` with `case_id` and every exact contract field/type. Status is `ok` only when source claims resolve, edit scope is satisfied, PPTX reopens, real render count matches, visual inspection passes, and no mandatory uncertainty remains. Otherwise keep the best editable partial result and name the blocker.

Finish with `python /skills/weekly-skill/scripts/result_guard.py validate`.


Review checks.notes_present.measured in presentation order. Only speaker body runs count. Missing links, incorrect backlinks, empty bodies and page counters require repair. Check relevance and ambiguous numeric text manually before delivery.
