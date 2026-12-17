---
name: traceable-scientific-visualization
description: Turn CSV or SQLite research data into publication-ready, editable figures whose chart choice, encodings, labels, units, uncertainty, caption, and exports are traceable to the source. Use for Bohrium 科研数据可视化 cases; never infer units, fabricate error bars, or beautify away inconvenient observations.
---

# Traceable Scientific Visualization

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, the data dictionary, source files, and `output_contract`. Work in `/app/work`; final editable SVG, PNG preview, data slice, caption, audit, and `result.json` belong in `/app/output`.

Run `python /skills/weekly-skill/scripts/result_guard.py init` before plotting so the exact output contract survives a renderer failure.

See `references/REFERENCES.md` for the open-source plotting systems used as design references; no gallery image or prepared case output is bundled.

## Establish the visual claim

Before plotting, write `/app/work/figure_spec.json` using `references/FIGURE_SPEC.md`. State the question, observational unit, x/y/group fields, units, aggregation, uncertainty definition, scale, ordering, target width, format, and accessibility constraints. Every visual channel must map to a named field or declared constant. If the case does not define a unit or uncertainty measure, label it unknown/not shown; never invent SD, SE, CI, significance, or causal direction.

Hash and preserve source bytes. For SQLite, inspect schema and issue one saved read-only `SELECT`; for CSV, record decoder and row count. Create a source-to-mark table: one raw/analysis row must be traceable to its plotted point or to a documented aggregation cell. Keep missing, duplicate, and outlier decisions in the audit; default to showing valid observations rather than deleting them.

## Choose and render

Use position before area/angle. Recommended gates:

- Distribution: jittered points plus box/violin only when sample size supports the summary; never show a bar of means alone.
- Group comparison: raw points plus interval/summary with exact definition and n.
- Continuous association: scatter; add a fit only if requested and label model/interval.
- Ordered time/dose: line only when order and connected observational unit are meaningful.
- Multivariate: facets or an honest color scale; avoid dual axes unless a supplied transformation makes the relation explicit.

Run the helper for supported cases:

```sh
python /skills/weekly-skill/scripts/render_figure.py DATA.csv /app/work/figure_spec.json /app/output
```

It writes `figure.svg`, `figure.png`, `plot_data.csv`, `caption.txt`, and `visual_audit.json`. SVG is the editable source and PNG is the inspection preview. Use the Okabe–Ito palette, redundant marker/line encodings when groups overlap, direct units on axes, descriptive titles rather than conclusions, and a zero baseline for bars. Do not truncate a quantitative axis merely to amplify differences; if a log scale is scientifically justified, label it and reject nonpositive values transparently.

For a case beyond the helper, create and save a case-specific plotting script with the same outputs and audit fields. Do not return recommendations without an actual figure.

## Inspect at delivery size

Open the real PNG at the requested physical width. Check all four edges, glyphs, legends, panel letters, color separation, grayscale distinguishability, tick density, minimum font/line sizes, and whether any mark hides data. Parse the SVG to confirm axis labels/units and editable text are present. Recompute the plotted data hash and verify mark/aggregation counts against `plot_data.csv`.

Caption must independently state population/data source, variables and units, n, exclusions, aggregation, error-bar/interval definition, statistical annotation method and multiplicity adjustment (or explicitly none), and transformations. Never let decorative polish substitute for a missing scientific definition.

Write `result.json` with exact `output_contract` fields/types and `case_id`, pointing to source hashes, figure spec, plotting code, plot data, SVG, PNG, caption, audit, status, and uncertainties. Mark partial if a required unit, font, glyph, export property, or statistical annotation could not be verified.

Finish with `python /skills/weekly-skill/scripts/result_guard.py validate`.

