# Run plan and stage contracts

The plan is case-specific JSON, not a hidden answer. Minimum top-level keys:

```json
{
  "case_id": "copied from case input",
  "question": "verbatim or faithful restatement",
  "observational_unit": "one row represents ...",
  "sources": [],
  "field_map": [],
  "joins": [],
  "cleaning_rules": [],
  "analysis": {"design": "...", "estimand": "...", "alpha": 0.05},
  "figures": [],
  "report_audience": "...",
  "output_contract_fields": []
}
```

Each stage audit must contain `status`, input/output paths and hashes, row counts where applicable, rules actually applied, warnings, unresolved items, software versions, and a rerun command. The manifest is an index; it does not replace the stage-specific audit.

