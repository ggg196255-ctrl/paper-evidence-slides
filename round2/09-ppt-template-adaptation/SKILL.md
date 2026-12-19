---
name: academic-template-adaptation
description: Adapt an academic presentation to an actual PPTX template while preserving master/layout inheritance, placeholder semantics, theme fonts/colors, aspect ratios, page-level evidence, and batch consistency. Use for 学术 PPT 模板与格式适配; do not restyle with a default theme or conceal overflow by unreadable text.
---

# Academic Template Adaptation

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, every scientific source, the supplied template, and any starting deck. Record exact slide count, required page types, audience/language, minimum fonts, color/font rules, export requirements, and `output_contract`. Work in `/app/work`; final editable and rendered artifacts belong under `/app/output`.

Initialize the exact output contract first: `python /skills/weekly-skill/scripts/result_guard.py init`.

## Index the real template

Before composing content, inventory slide size, theme fonts/colors, masters, layouts, placeholder IDs/types/boxes, sample slides, footer/page-number fields, background, and permitted logo regions. Save `/app/work/template_index.json` with hashes of `ppt/theme`, `ppt/slideMasters`, and `ppt/slideLayouts`. A layout's visible name is not enough; select it by master relationship and placeholder signature.

Build a role-to-layout map for cover, section, question, method, result, comparison, limitation, and take-away pages. If the required role lacks a layout, choose the closest inherited layout and document the deviation. Do not create an unrelated default master. Preserve the actual slide dimensions and theme; use explicit font/color overrides only when the case requires them, with a reason.

## Fit evidence into placeholders

Extract the full source and create a page-level evidence ledger. Each slide has one supported claim, required bullets/visuals, non-redundant speaker notes, and locators to source page/figure/table. Map content to placeholder IDs in `/app/work/adaptation_plan.json`; record estimated density, chosen font step, figure crop/fit rule, and any deviation.

Write titles and body into inherited placeholders. Keep recurring branding, footer, and slide numbering in the master/layout rather than duplicating shapes. Use theme fonts and colors. Maintain a documented size/spacing ladder at or above the case minimum. For overflow, shorten supported copy, use a compatible layout, or split within the page limit; never hide text, push it outside canvas, or shrink it below minimum.

Scale figures proportionally. Crop only decorative margins unless the case authorizes panel cropping; retain axes, legend, units, and labels. Align figure numbers with source references. Prefer native editable charts/tables when complete data are supplied.

## Batch checks and real rendering

Save to a new PPTX, reopen it, and compare template-critical OOXML hashes. Export with the provided Office renderer to PDF and per-slide PNGs. Inspect every page for clipping, substitutions, figure legibility, footer consistency, title/baseline alignment, and page count. Run:

```sh
python /skills/weekly-skill/scripts/deck_preflight.py /app/output/deck.pptx /app/output/preflight.json \
  --template TEMPLATE.pptx --pdf /app/output/deck.pdf --previews '/app/output/slide-*.png' \
  --min-font-pt CASE_MINIMUM
```

Also measure batch consistency: master/layout relationship, title/footer positions, theme-font usage, page numbering, margins, and role-appropriate layout. Put deviations in `adaptation_report.json` with slide, property, expected, measured, severity, and remediation. Repair, rerender, and recheck.

## Deliver

Return editable PPTX, PDF, all PNG previews, template index, adaptation plan/report, evidence map, preflight, and change record. Build `result.json` from the exact case contract with `case_id`, actual paths, status, sources, uncertainty, renderer/tool versions, and template hash. Status is `ok` only when the actual template is inherited, source claims resolve, batch checks pass, and a real render was inspected. Missing fonts, layouts, renderers, or sources produce an explicit partial result.

Read `references/TEMPLATE_CHECKS.md` when interpreting template-critical failures, then run `python /skills/weekly-skill/scripts/result_guard.py validate`.


When a case specifies geometry or page roles, add --policy /app/work/policy.json to the command above. Build this from the approved plan before editing, never from output. Example {"canvas_emu":"template","layouts":{"1":["ppt/slideLayouts/slideLayout1.xml","ppt/slideLayouts/slideLayout2.xml"]}}. Use [cx,cy] for explicit EMU dimensions. Omit unconstrained keys and pages. Page numbers follow final presentation order. Verify every measured inheritance chain and the policy against the case before accepting all_pass.
