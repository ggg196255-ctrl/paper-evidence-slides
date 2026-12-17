# Analysis plan schema

Minimum JSON fields:

```json
{
  "question": "scientific question stated by the case",
  "outcome": "numeric column",
  "group": "optional categorical column",
  "predictor": "optional numeric column",
  "design": "independent",
  "unit": "unit from dictionary, or unknown",
  "alpha": 0.05,
  "confidence": 0.95,
  "duplicate_policy": "keep",
  "outlier_policy": "report_only",
  "missing_tokens": ["", "NA", "N/A"],
  "sqlite_query": "optional SELECT ...",
  "seed": 20261217
}
```

`outcome` is required. Supply either `group`, `predictor`, or neither for descriptive-only work. `duplicate_policy` may be `keep` or `drop_exact`; the latter must be authorized by the case. The helper deliberately supports independent groups and bivariate correlation only. Paired, repeated, survival, clustered, censored, weighted, or causal analyses require a case-specific script and must not be squeezed into this interface.

