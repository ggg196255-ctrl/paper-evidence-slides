---
name: scientific-series-style-lock
description: Reuse supplied scientific figure assets and unify a related figure series while locking scientific nodes, edges, labels, orientation, and object counts, then deliver editable SVG, PNG previews, reusable asset mappings, style configuration, and audit evidence. Use for Bohrium 系列图的素材与风格统一 cases requiring image-generation tools without scientific-content drift.
---

# Scientific Series Style Lock

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, every source figure/asset/reference, and the entire `output_contract`. Work in `/app/work`; actual unified SVGs, PNG previews, ledgers/configuration, audits, and `result.json` belong in `/app/output`. Do not invent scientific objects from a style reference.

Initialize the exact output contract first: `python /skills/weekly-skill/scripts/result_guard.py init`.

See `references/REFERENCES.md` for the open-source SVG/rendering projects informing deterministic assembly and preview verification.

## Freeze content before styling

Create `/app/work/content_ledger.json` for every figure: figure ID, canvas orientation/aspect, ordered panels, each scientific object and count, labels, nodes, directed/undirected edges, arrow direction, containment, relative stage/order, and immutable colors/symbols if semantically meaningful. Record ambiguous items rather than resolving them aesthetically. Hash every input.

Create `/app/work/style_config.json` from `references/STYLE_SCHEMA.json`. Separate semantic roles (`treatment`, `control`, `substrate`, `product`, `activation`, `inhibition`) from literal colors/icons. Build `asset_map` entries that bind a scientific object ID to one supplied or generated asset hash. The same object must resolve to the same asset across the series unless the case explicitly calls for a state variant.

## Generate assets, not new science

Use the available image-generation tool when the case requests it. Give it the actual supplied asset/reference images and the smallest possible target: one isolated object/state or a masked style edit. Request a transparent background for reusable cutouts. Prompt with material, viewpoint, stroke/fill, lighting, and prohibited changes, but never ask it to reinterpret labels, arrows, topology, node counts, or stages.

Reject an asset if its silhouette/state/count conflicts with the ledger. Save accepted assets with content hashes and source/reference provenance in `asset_map.json`. Never rely on the model to render scientific text correctly; typeset labels and arrows as editable vector elements after image generation.

## Assemble the series deterministically

Use SVG as the canonical composition. Preserve the source orientation, panel order, topology, node counts, edge directions, and relative relationships. Reuse asset symbols with `<defs>/<symbol>/<use>` or stable grouped IDs; use style variables/classes instead of per-object ad hoc colors. Apply one font family/fallback stack, label hierarchy, line-width scale, corner radius, arrowhead geometry, palette, padding, and panel-letter placement across every figure.

Render a PNG preview from each SVG at the contract size. If only a raster source exists, preserve untouched pixels outside explicit masks; generate/repair the masked region, then overlay exact vector labels and arrows. Do not redraw a full scene merely to change style when it risks content drift.

## Run three-way verification

1. **Content** — compare each output to `content_ledger.json`: orientation, panel/node/object/edge counts, edge directions, exact labels, and protected spatial relationships.
2. **Asset** — every required object resolves through `asset_map.json`; reused IDs have identical source hashes; no unrequested asset appears.
3. **Style** — all SVGs resolve the same role colors, typography, strokes, arrowheads, spacing, and panel conventions from `style_config.json`.

Run the structural helper:

```sh
python /skills/weekly-skill/scripts/audit_series.py /app/work/style_config.json /app/output/series_audit.json /app/output/*.svg
```

Open every real PNG preview and inspect scientific legibility, crop boundaries, text, arrows, overlap, and consistent object appearance. Structural checks cannot certify scientific correctness by themselves.

Write `result.json` with exact case fields/types and `case_id`, pointing to SVG/PNG outputs, content ledger, asset mapping, style config, audits, sources, status, and uncertainties. Mark partial when any protected relation or requested asset cannot be verified. An attractive but content-drifting series is a failure.

Finish with `python /skills/weekly-skill/scripts/result_guard.py validate`.


Optional style_rules bind semantic paint to individual SVG IDs. Example: `"style_rules":[{"id":"drug","property":"fill","role":"treatment"},{"file":"a.svg","id":"ref","property":"stroke","value":"#777777"}]`. Omit file for all figures. Supply one palette role or literal per rule. Only direct fill/stroke and simple inline overrides (hex or none) are checked. Stylesheets, inherited paint and gradients require manual review and cannot certify a rule. Inspect rendered children and external styling separately. Unmapped colors are informational.

Each file selector must match an exact input basename in this invocation. Unmatched rules appear in unmatched_style_rules and fail the series audit.
