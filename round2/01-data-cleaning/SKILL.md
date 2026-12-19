---
name: auditable-aggregate-cleaning
description: Clean published aggregate-table transcriptions with explicit dictionaries, unit/QC rules, and workorders while preserving every raw value and producing row/field-level audit evidence. Use for Bohrium 科研数据清洗与处理 cases; do not infer population statistics or silently impute missing or invalid source values.
---

# Auditable Aggregate Cleaning

Treat the case as a transcription-repair task, not raw experimental data. Read `/input/case.json`, `task.md`, `environment/resources.yaml`, the complete aggregate tables, dictionary, per-metric unit/QC rules, and cleaning workorder before changing anything. The actual files control facts. Work in `/app/work`; final files and `result.json` belong in `/app/output`.

Initialize a contract-complete partial result before data work: `python /skills/weekly-skill/scripts/result_guard.py init`.

## Freeze inputs and the contract

Inventory every input with byte size and SHA-256. Detect encoding and delimiter from bytes; never overwrite a source. Copy the exact raw tables to `/app/work/raw/` and record the chosen decoder. Read all fields and types in `output_contract`; the final `result.json` must contain `case_id` plus every field with the requested type.

Convert the supplied dictionary, QC/unit rules, and workorder into `/app/work/cleaning_spec.json` using `references/SPEC.md`. This is a transcription of explicit rules, not an invitation to invent them. Unknown units, ambiguous mojibake, unsupported dates, conflicting duplicate rows, or absent dictionary fields are blockers for the affected cells. Do not infer population distributions, winsorize, interpolate, or impute missing/invalid aggregate values.

## Apply only authorized transformations

Run:

```sh
python /skills/weekly-skill/scripts/clean_aggregate.py DATA_TABLE /app/work/cleaning_spec.json /app/output
```

Permitted operations are those explicitly present in the spec: Unicode normalization; surrounding-space cleanup; declared missing-token recognition; lossless type parsing; declared date formats; exact category maps; explicit source-unit to target-unit conversion; stated precision; and duplicate resolution using the stated real key and policy. A physically out-of-range cell remains missing in the clean table and is logged as invalid; it is never clipped or filled. A duplicate conflict remains unresolved unless the workorder gives a deterministic precedence rule.

Keep identifiers as strings when leading zeros matter. Use `Decimal` for conversions and rounding. Preserve a printable raw token beside every change in `changes.csv`; put every missing, invalid, ambiguous, or conflicting item in `issues.csv`. `clean.csv` must never contain a value that cannot be derived from one input token plus one named rule.

## Reconcile the report

The script writes `clean.csv`, `changes.csv`, `issues.csv`, and `quality.json`. Check these invariants manually and with code:

1. `input_rows = output_rows + dropped_duplicate_rows`; no unexplained loss.
2. Per-column missing and invalid counts equal the actual blank/flagged cells.
3. Every changed cell has raw value, cleaned value, action, and rule ID.
4. Every unit conversion names source unit, target unit, and exact factor.
5. Duplicate groups use the declared key and preserve all conflicting raw rows in the issue log.
6. Re-running with the same bytes and spec yields byte-identical CSV/JSON outputs.

If a required field cannot be repaired, deliver unaffected rows and mark status `partial`; do not mark `ok` merely because files were written. Write `/app/output/result.json` from the actual contract, pointing to the clean table, rule/spec, change and issue logs, quality report, input hashes, status, and uncertainties. Re-open each output and recompute the report counts before finishing.

Finish with `python /skills/weekly-skill/scripts/result_guard.py validate`; fix missing contract fields before returning.

## Failure boundaries

- Stop on a source hash change during the run.
- Do not guess an encoding when two decoders produce plausible but different scientific tokens; record both candidates.
- Do not convert a unit without a supplied mapping and dimension match.
- Do not collapse near-duplicates unless the workorder defines canonicalization and a real key.
- Do not call invalid/missing published aggregates zero.
- Do not claim scientific correctness from a clean parser run; the dictionary and workorder remain authoritative.

