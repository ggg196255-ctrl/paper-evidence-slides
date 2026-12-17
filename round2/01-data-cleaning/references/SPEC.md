# Cleaning spec

`clean_aggregate.py DATA_TABLE cleaning_spec.json OUTPUT_DIR` accepts:

```json
{
  "encoding": "auto",
  "delimiter": "auto",
  "key_columns": ["study_id", "metric"],
  "duplicate_policy": "error",
  "columns": {
    "study_id": {"type": "string", "strip": true, "required": true},
    "metric": {"type": "string", "strip": true, "category_map": {}},
    "value": {
      "type": "decimal", "missing_tokens": ["", "NA", "-999"],
      "min": "0", "max": "100", "decimals": 3,
      "unit_column": "unit", "target_unit": "mg/L",
      "unit_factors": {"mg/L": "1", "ug/mL": "1"}
    },
    "date": {"type": "date", "formats": ["%Y-%m-%d"]}
  }
}
```

Supported types are `string`, `integer`, `decimal`, `date`, and `category`. `duplicate_policy` is `error`, `keep_first`, or `keep_last`; use a keep policy only when the actual workorder authorizes it. Decimal bounds are inclusive. Unit factors multiply the source value to the target unit. `required` reports blanks but does not fill them.

The spec itself is evidence: each rule should carry only values copied from the actual dictionary/workorder. If the provided files use another shape, the Agent creates this normalized spec and retains the originals and mapping notes in `/app/work`.

