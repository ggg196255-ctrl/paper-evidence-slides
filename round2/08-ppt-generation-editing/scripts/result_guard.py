#!/usr/bin/env python3
"""Initialize and validate a Harbor case's exact result contract using stdlib only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def schema_for(case):
    contract = case.get("output_contract", {})
    if isinstance(contract, dict) and isinstance(contract.get("schema"), dict):
        return contract["schema"]
    return contract if isinstance(contract, dict) else {}


def default_for(schema):
    if not isinstance(schema, dict):
        return None
    if "default" in schema:
        return schema["default"]
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        return {k: default_for(v) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return []
    if kind == "string":
        return ""
    if kind == "boolean":
        return False
    return None


def required(case):
    schema = schema_for(case)
    if isinstance(schema.get("required"), list):
        return list(schema["required"])
    if isinstance(schema.get("properties"), dict):
        return list(schema["properties"])
    metadata = {"description", "notes", "format", "example", "schema", "required"}
    return [k for k in schema if k not in metadata]


def skeleton(case):
    schema = schema_for(case)
    obj = default_for(schema) if "properties" in schema else {k: None for k in required(case)}
    if not isinstance(obj, dict):
        obj = {}
    obj["case_id"] = case.get("case_id", case.get("id", ""))
    obj.setdefault("status", "partial")
    obj.setdefault("sources", [])
    obj.setdefault("uncertainty", [])
    obj.setdefault("change_records", [])
    return obj


def init(case_path: Path, out_path: Path):
    case = load(case_path)
    obj = skeleton(case)
    if out_path.exists():
        existing = load(out_path)
        if isinstance(existing, dict):
            obj.update(existing)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "initialized", "path": str(out_path), "keys": sorted(obj)}, ensure_ascii=False))


def validate(case_path: Path, result_path: Path):
    case, result = load(case_path), load(result_path)
    errors, warnings = [], []
    if not isinstance(result, dict):
        errors.append("result.json must be a JSON object")
        result = {}
    missing = [k for k in required(case) if k not in result]
    if missing:
        errors.append("missing output_contract keys: " + ", ".join(missing))
    expected = case.get("case_id", case.get("id"))
    if expected is not None and result.get("case_id") != expected:
        errors.append("case_id does not match /input/case.json")
    if result.get("status") not in {"success", "ok", "partial", "unable", "refused"}:
        warnings.append("status should honestly describe completion")
    if result.get("status") not in {"success", "ok"} and not result.get("uncertainty"):
        warnings.append("non-success result should explain limits in uncertainty")
    report = {"valid": not errors, "errors": errors, "warnings": warnings}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not errors else 2)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    i = sub.add_parser("init")
    i.add_argument("--case", type=Path, default=Path("/input/case.json"))
    i.add_argument("--out", type=Path, default=Path("/app/output/result.json"))
    v = sub.add_parser("validate")
    v.add_argument("--case", type=Path, default=Path("/input/case.json"))
    v.add_argument("--result", type=Path, default=Path("/app/output/result.json"))
    args = p.parse_args()
    if args.command == "init":
        init(args.case, args.out)
    else:
        validate(args.case, args.result)


if __name__ == "__main__":
    main()
