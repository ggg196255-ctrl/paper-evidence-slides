---
name: exact-scientific-label-layout
description: Correct scientific figure labels and produce the explicitly requested Chinese, English, or bilingual layout from supplied authoritative text while preserving every non-target shape, color, arrow, and relationship. Use for Bohrium 文字修正与中英双语排版 cases; never translate terminology independently or trust an image model to spell final labels.
---

# Exact Scientific Label Layout

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, every source image/vector, the authoritative correction/glossary table, font requirements, target language, and full `output_contract`. Work in `/app/work`; actual updated figure, preview, label audit, sources, and `result.json` belong in `/app/output`.

Initialize the exact output contract first: `python /skills/weekly-skill/scripts/result_guard.py init`.

See `references/REFERENCES.md` for the open-source font and SVG rendering systems informing glyph-preserving validation.

## Build an exact change contract

Hash each input. Write `/app/work/labels.json` using `references/LABEL_SCHEMA.json`. For every target record stable ID/location/object anchor, exact old token, exact approved Chinese and/or English string, required language, unit/symbol code points, line-break permission, alignment, and minimum size. Copy text from the supplied table; do not translate, abbreviate, pluralize, change capitalization, normalize scientific symbols into different characters, or drop qualifiers to make text fit.

Create a preservation ledger for all non-target objects: stable SVG IDs where available; otherwise masks/bounding boxes plus hashes of untouched regions. Record shape/node/edge/arrow counts and relations. Only listed label regions may change.

## Edit with a text-safe workflow

Prefer direct vector editing. Replace target `<text>/<tspan>` content while keeping object anchors and non-target groups unchanged. For longer labels, resolve layout in this order: use allowed line breaks at semantic boundaries; expand the label box into verified whitespace; adjust position without crossing its leader/anchor; reduce font size only to the case minimum. Never cover a node, arrowhead, scale bar, data mark, or another label.

For raster sources, use the image-generation/editing tool only to remove/repair the old text inside an explicit mask. Preserve all pixels outside the mask, then typeset the authoritative final text as a deterministic vector overlay. Do not ask the image model to spell the final scientific label. Composite to an editable SVG (embedded repaired raster plus vector text) and render the requested PNG or other preview.

Language is controlled solely by the case:

- `zh`: render only approved Chinese labels.
- `en`: render only approved English labels.
- `bilingual`: render both supplied strings in the specified order and pairing; do not manufacture a missing translation.

Keep numbers, signs, Greek letters, superscripts/subscripts, chemical formulae, and units exact. Distinguish visually similar code points such as `μ`/`u`, `−`/`-`, `×`/`x`, and superscript `²`/plain `2` according to the authoritative text.

## Audit text and preservation

Run:

```sh
python /skills/weekly-skill/scripts/label_audit.py /app/work/labels.json /app/output/updated.svg /app/output/label_audit.json --source SOURCE.svg
```

Omit `--source` only when no source SVG exists and clearly state that preservation was visually/pixel checked instead. The helper verifies exact target text, forbidden old tokens, language, required IDs, and byte-stable protected SVG subtrees. It does not detect visual overlap.

Render and inspect the real preview at delivery size. Check clipping, overlap, leader/anchor association, line spacing, font fallback, glyph substitution, and that every non-target shape/color/relation is unchanged. For raster edits, compare outside-mask pixels and report the measured difference; any unexplained change is failure.

Write `result.json` with exact case fields/types and `case_id`, linking updated figure/preview, `labels.json`, label audit, preservation comparison, source hashes, change log, status, and uncertainties. Mark partial if a supplied font is unavailable, an approved translation is missing, exact glyph rendering fails, or non-target preservation cannot be established. A fluent but unauthorized translation is incorrect.

Finish with `python /skills/weekly-skill/scripts/result_guard.py validate`.


Each label or protected ID must be unique within each supplied SVG. See duplicate_ids in the audit. Reuse across files is allowed.
