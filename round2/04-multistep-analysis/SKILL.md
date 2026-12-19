---
name: checkpointed-scientific-analysis
description: Orchestrate research data import, validation, cleaning, statistical analysis, visualization, and reporting as a checkpointed evidence graph with hashes, row-count reconciliation, failure recovery, and contract-complete outputs. Use for Bohrium 多步骤数据分析 Agent cases; never continue downstream from a failed gate or silently change the analysis population.
---

# Checkpointed Scientific Analysis

Read `/input/case.json`, `task.md`, `environment/resources.yaml`, all source/data-dictionary files, and the complete `output_contract`. Work in `/app/work`; final artifacts and `result.json` belong in `/app/output`. Actual source bytes and schemas are authoritative.

Initialize `/app/output/result.json` first with `python /skills/weekly-skill/scripts/result_guard.py init`.

See `references/REFERENCES.md` for the open-source pipeline/versioning ideas adapted into the lightweight checkpoint manifest.

## Build the evidence graph

Create `/app/work/run_plan.json` from `references/RUN_PLAN.md`. Define the question, observational unit, source tables, keys, units, joins, missing/duplicate/outlier policies, analysis design, requested figures, report audience, and output contract. Unresolved units, keys, pairing, or category semantics are blocking—not prompts to guess.

Initialize a manifest:

```sh
python /skills/weekly-skill/scripts/workflow_guard.py init /input/case.json /app/work/manifest.json
```

Execute six stages in order. Each stage must consume immutable, hashed artifacts from the previous accepted stage and produce an artifact plus machine-readable audit. Save useful partial outputs early.

1. **Inventory** — enumerate files/tables, hashes, encodings, schemas, row counts, keys, dictionaries, and exact SQLite read-only queries.
2. **Align** — map source fields to canonical names with source field, meaning, type, unit, conversion, and confidence; reconcile join cardinality before joining.
3. **Clean** — apply only plan-authorized rules; preserve raw values and emit change/issue logs. Reconcile `input = retained + intentionally removed`, with reasons.
4. **Analyze** — choose methods from verified design and assumptions; output exact n, estimate, test/statistic, effect size, interval, multiplicity handling, code, seed, and versions. Never substitute a convenient test for a blocked design.
5. **Visualize** — render actual editable figure plus preview from the saved analysis table; axes, units, aggregation, uncertainty, and caption must agree with analysis JSON.
6. **Report** — populate tables and prose from machine-readable results, not manual retyping. Every headline number carries an artifact/JSON pointer.

After each successful stage record it:

```sh
python /skills/weekly-skill/scripts/workflow_guard.py record /app/work/manifest.json STAGE INPUT_PATH OUTPUT_PATH AUDIT_PATH ok
```

If a gate fails, record `partial` or `blocked`, preserve its diagnostic, and do not run dependent stages as if accepted. Fix only the failed stage and descendants; do not restart or silently mutate accepted ancestors.

## Mandatory gates

- Inventory: all sources hashed; loaded rows/columns equal source; queries saved.
- Alignment: canonical fields have evidence; units dimensionally compatible; joins have expected one-to-one/one-to-many cardinality and unmatched-key counts.
- Cleaning: every removed/changed cell has a reason; missing is never zero by default; outliers are reported and retained unless exclusion was pre-authorized.
- Analysis: design and exact population are explicit; assumptions checked; p values paired with effect and uncertainty; code reruns deterministically.
- Visualization: mark/aggregation counts reconcile; no invented uncertainty; editable file and rendered preview pass visual inspection.
- Report: all numbers resolve to structured results; limitations and partial status survive into the conclusion.

Run final verification:

```sh
python /skills/weekly-skill/scripts/workflow_guard.py verify /app/work/manifest.json
```

## Deliver against the contract

Write `/app/output/result.json` with `case_id` and every original `output_contract` field/type. Include or point to the plan, manifest, field map, clean data, change/issue logs, statistics, code, figure/source data, caption, report, source hashes, versions, status, and uncertainties. Do not invent benchmark comparisons or claim tools/checks that were not run. `ok` requires every mandatory stage and output-contract field to be verified; otherwise return the best honest partial result with the exact blocked stage and recovery action.

Then run `python /skills/weekly-skill/scripts/result_guard.py validate`.


The primary input defaults to the previous output (case input for inventory). Byte-identical copies are valid. For multiple inputs add `"predecessors":[{"stage":"inventory","input":"inventory.csv"},{"stage":"case","input":"case.json"}]` to the audit JSON. Include the immediate predecessor and bind the primary input. Each link may declare `"transform":{"method":"extract column A","from_sha256":"...","to_sha256":"..."}` with actual parent output and derived input digests. Both commands recheck files. Method correctness requires independent inspection. Use stable absolute paths.
