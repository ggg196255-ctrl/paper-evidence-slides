"""Deterministic, non-imputing cleaner for published aggregate transcriptions."""
import re
import csv, hashlib, json, sys, unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from pathlib import Path

ENCODINGS = ("utf-8-sig", "utf-16", "gb18030", "cp1252")

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write_json(path, value): Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def decode(path, requested):
    raw = Path(path).read_bytes(); candidates = (requested,) if requested and requested != "auto" else ENCODINGS; successes = []
    for name in candidates:
        try:
            text = raw.decode(name); penalty = text.count("\ufffd") + sum(text.count(mark) for mark in ("Ã", "Â", "â€")); successes.append((penalty, name, text))
        except (UnicodeDecodeError, LookupError): pass
    if not successes: raise ValueError("No declared/common decoder can read the source bytes.")
    successes.sort(key=lambda item: (item[0], ENCODINGS.index(item[1]) if item[1] in ENCODINGS else -1)); return successes[0][1], successes[0][2]

def norm(value, strip=True):
    value = unicodedata.normalize("NFKC", value); return value.strip() if strip else value

def parse_decimal(value, rule):
    point = rule.get("decimal_separator", ".")
    group = rule.get("thousands_separator")
    if point not in (".", ",") or group not in (None, ".", ",", " ", "'") or point == group:
        raise ValueError("invalid or conflicting separators")
    integer = r"\d+"
    if group:
        integer = rf"(?:\d+|\d{{1,3}}(?:{re.escape(group)}\d{{3}})+)"
    sep = re.escape(point)
    if not re.fullmatch(rf"[+-]?(?:{integer}(?:{sep}\d*)?|{sep}\d+)(?:[eE][+-]?\d+)?", value):
        raise InvalidOperation
    if group:
        value = value.replace(group, "")
    return Decimal(value.replace(point, "."))


def transform(raw, rule, row):
    value = norm(raw, rule.get("strip", True))
    if value in {str(token) for token in rule.get("missing_tokens", [""])}: return "", "missing", "declared missing token"
    kind = rule.get("type", "string")
    if kind == "string": cleaned = value.casefold() if rule.get("casefold") else value
    elif kind == "category":
        mapping = {norm(str(k)): str(v) for k, v in rule.get("category_map", {}).items()}
        if value not in mapping: return "", "invalid", "category absent from declared map"
        cleaned = mapping[value]
    elif kind == "integer":
        try:
            number = Decimal(value)
            if number != number.to_integral_value(): raise InvalidOperation
            cleaned = str(number.to_integral_value())
        except InvalidOperation: return "", "invalid", "not an exact integer"
    elif kind == "decimal":
        try:
            number = parse_decimal(value, rule); unit_column = rule.get("unit_column")
            if unit_column:
                source_unit = norm(row.get(unit_column, "")); factors = {norm(str(k)): Decimal(str(v)) for k, v in rule.get("unit_factors", {}).items()}
                if source_unit not in factors: return "", "invalid", f"unknown source unit {source_unit!r}"
                number *= factors[source_unit]
            if rule.get("min") is not None and number < Decimal(str(rule["min"])): return "", "invalid", "below declared minimum"
            if rule.get("max") is not None and number > Decimal(str(rule["max"])): return "", "invalid", "above declared maximum"
            if rule.get("decimals") is not None: number = number.quantize(Decimal(1).scaleb(-int(rule["decimals"])), rounding=ROUND_HALF_EVEN)
            cleaned = format(number, "f")
        except (InvalidOperation, ValueError): return "", "invalid", "ambiguous or invalid decimal under declared separators"
    elif kind == "date":
        cleaned = None
        for pattern in rule.get("formats", []):
            try: cleaned = datetime.strptime(value, pattern).date().isoformat(); break
            except ValueError: pass
        if cleaned is None: return "", "invalid", "date does not match declared formats"
    else: return "", "invalid", f"unsupported type {kind!r}"
    return cleaned, "ok", "declared normalization"

def main():
    if len(sys.argv) != 4: raise SystemExit("usage: clean_aggregate.py DATA_TABLE cleaning_spec.json OUTPUT_DIR")
    data_path, spec_path, out = map(Path, sys.argv[1:]); spec = json.loads(spec_path.read_text(encoding="utf-8-sig")); encoding, text = decode(data_path, spec.get("encoding", "auto"))
    delimiter = spec.get("delimiter", "auto"); delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter if delimiter == "auto" else delimiter
    reader = csv.DictReader(text.splitlines(), delimiter=delimiter)
    if reader.fieldnames is None: raise ValueError("Source has no header.")
    columns = spec.get("columns", {}); missing_columns = sorted(set(columns) - set(reader.fieldnames))
    if missing_columns: raise ValueError(f"Dictionary columns absent from source: {missing_columns}")
    out.mkdir(parents=True, exist_ok=True); rows, changes, issues = [], [], []
    for row_number, raw_row in enumerate(reader, 2):
        clean = dict(raw_row)
        for column, rule in columns.items():
            raw = raw_row.get(column, ""); value, state, reason = transform(raw, rule, raw_row); clean[column] = value
            if norm(raw) != value: changes.append({"row": row_number, "column": column, "raw": raw, "cleaned": value, "action": state, "rule": reason})
            if state != "ok": issues.append({"row": row_number, "column": column, "raw": raw, "issue": state, "reason": reason})
        rows.append((row_number, clean))
    keys = spec.get("key_columns", []); groups = {}
    for item in rows: groups.setdefault(tuple(item[1].get(column, "") for column in keys), []).append(item)
    policy = spec.get("duplicate_policy", "error"); kept, dropped = [], 0
    for key, group in groups.items():
        if keys and len(group) > 1:
            for row_number, row in group: issues.append({"row": row_number, "column": ",".join(keys), "raw": repr(key), "issue": "duplicate", "reason": f"group size {len(group)}; policy {policy}"})
            if policy == "error": kept.extend(group)
            elif policy in ("keep_first", "keep_last"): kept.append(group[0] if policy == "keep_first" else group[-1]); dropped += len(group) - 1
            else: raise ValueError(f"Unsupported duplicate policy: {policy}")
        else: kept.extend(group)
    kept.sort(key=lambda item: item[0]); headers = list(reader.fieldnames)
    with (out / "clean.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n"); writer.writeheader(); writer.writerows(row for _, row in kept)
    for name, records, fields in (("changes.csv", changes, ["row", "column", "raw", "cleaned", "action", "rule"]), ("issues.csv", issues, ["row", "column", "raw", "issue", "reason"])):
        with (out / name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n"); writer.writeheader(); writer.writerows(records)
    quality = {"status": "complete" if not any(item["issue"] in ("invalid", "duplicate") for item in issues) else "partial", "input": {"path": str(data_path), "sha256": sha(data_path), "encoding": encoding, "delimiter": delimiter}, "spec_sha256": sha(spec_path), "input_rows": len(rows), "output_rows": len(kept), "dropped_duplicate_rows": dropped, "changed_cells": len(changes), "issues": len(issues), "issue_counts": {kind: sum(item["issue"] == kind for item in issues) for kind in sorted({item["issue"] for item in issues})}, "imputation_performed": False}
    write_json(out / "quality.json", quality)
    if sha(data_path) != quality["input"]["sha256"]: raise RuntimeError("Source changed during run.")

if __name__ == "__main__": main()

