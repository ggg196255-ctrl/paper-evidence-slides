# Figure specification

Example interface (values are illustrative, not formal-case answers):

```json
{
  "question": "show the relationship without causal language",
  "kind": "scatter",
  "x": "predictor",
  "y": "outcome",
  "hue": "optional_group",
  "x_label": "Predictor",
  "y_label": "Outcome",
  "x_unit": "a.u.",
  "y_unit": "MPa",
  "scale": "linear",
  "width_in": 7.0,
  "height_in": 4.6,
  "dpi": 300,
  "title": "Descriptive relationship",
  "caption": "Case-specific factual caption text",
  "seed": 20261217
}
```

Supported kinds: `scatter`, `box_points`, `histogram`, and `line`. For `line`, provide an explicitly ordered x field; rows are not automatically connected across subjects. Units must come from the case dictionary. The helper does not calculate inferential annotations.


With box_points and hue, visual_audit.json lists box_groups with x, hue and n for each observed combination after complete-case filtering. Match point colors to the legend and reconcile counts against plot_data.csv.
