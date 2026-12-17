---
name: evidence-bound-statistics
description: Run auditable descriptive and inferential statistics on CSV or SQLite research data, selecting tests from the actual design and assumptions and pairing every p value with effect size, uncertainty, exclusions, and reproducible evidence. Use for Bohrium 统计分析与结果解读 cases; never infer units, pairing, or causal claims from column names alone.
---

# Evidence-bound Statistics

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, the data dictionary, and every actual data/database file. Work in `/app/work`; put final artifacts and contract-shaped `result.json` in `/app/output`. The supplied files override labels or assumptions in the prompt.

Run `python /skills/weekly-skill/scripts/result_guard.py init` immediately so downstream failure still yields an honest, contract-complete partial record.

See `references/REFERENCES.md` for the audited open-source design references. They inform method selection and evidence structure; no formal-case answers or vendored project code are included.

## Lock the estimand before computing

Write `/app/work/analysis_plan.json` using `references/PLAN.md`. Record the scientific question, outcome, grouping/predictor fields, design (`independent`, `paired`, or `repeated`), units, population represented, alpha, multiplicity family, and every authorized cleaning rule. If units, pairing key, category order, or database table is ambiguous, stop the affected analysis and report the ambiguity. Do not convert missing values to zero, delete outliers merely because they are extreme, or choose a method because it gives a smaller p value.

Inventory inputs with SHA-256. For SQLite, inspect tables, schema, keys, row counts, and a small sample; run only a read-only `SELECT` and save the exact query. For CSV, preserve bytes and decoder. Reconcile loaded row/column counts to the source before analysis.

## Produce the calculation evidence

Run the deterministic helper after the plan is explicit:

```sh
python /skills/weekly-skill/scripts/analyze.py DATA_OR_DB /app/work/analysis_plan.json /app/output
```

The helper writes `analysis_data.csv`, `data_audit.json`, and `statistics.json`. It reports missingness, exact duplicates, IQR flags, complete-case counts, assumptions, method, estimates, effect sizes, intervals, and software versions. It never silently excludes flagged outliers. Use the generated analysis dataset—not a manually retyped table—for any additional calculation or plot.

Method gate:

1. Describe each analysis variable with n/missing, mean/SD, median/IQR, min/max and units.
2. Respect design before distribution: paired data require verified pairs; repeated measures are not independent groups.
3. For two independent groups, use Welch t only when the outcome is plausibly continuous and diagnostics support a mean-based analysis; otherwise use Mann–Whitney with rank-biserial effect. Never use equal-variance t by default.
4. For three or more independent groups, use one-way ANOVA only when its assumptions are defensible; otherwise use Kruskal–Wallis. If post-hoc comparisons are requested, define the family first and adjust all p values (Holm by default).
5. Correlation uses Pearson only for a linear, continuous relationship without dominating outliers; otherwise use Spearman. Correlation is not causation.
6. Report test statistic, degrees of freedom when defined, p value, compatible effect size, confidence interval, exact n per analysis, and decision threshold together. A non-significant result is not evidence of equivalence.

For assumptions with large samples, do not let a normality p value alone decide the test; inspect distribution/QQ/residual evidence and robustness. When a requested model is outside the helper's boundary, run a transparent scientific-Python script, save that script and intermediate data, and follow the same evidence fields.

## Reconcile interpretation

Cross-check every number in the narrative against `statistics.json`. State direction and magnitude before significance; distinguish statistical evidence from practical importance; identify the sampled population, units, exclusions, multiplicity correction, and remaining uncertainty. Use cautious language such as “compatible with” or “evidence of an association,” never “proved.”

Write `result.json` from the actual `output_contract`, preserving every required field/type and `case_id`. Link source hashes, query, plan, analysis data, audit, statistics, code, figures, status, and uncertainties. Mark `partial` if any required analysis is blocked, unsupported, or not independently reproducible. Re-open all outputs and verify reported row counts, hashes, and p/effect/CI values before finishing.

Run `python /skills/weekly-skill/scripts/result_guard.py validate` as the final gate.

