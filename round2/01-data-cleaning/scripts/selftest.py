"""Synthetic test only; not an official case or scientific dataset."""
import csv, json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temporary:
    work = Path(temporary); data = work / "input.csv"; spec = work / "spec.json"; out = work / "out"
    data.write_text("id,value,unit\n A ,1.5,mg/L\nB,-999,mg/L\nC,999,mg/L\nA,1.5,mg/L\n", encoding="utf-8")
    spec.write_text(json.dumps({"key_columns": ["id"], "duplicate_policy": "keep_first", "columns": {"id": {"type": "string"}, "value": {"type": "decimal", "missing_tokens": ["", "-999"], "min": "0", "max": "10", "unit_column": "unit", "unit_factors": {"mg/L": "1"}}}}), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "clean_aggregate.py"), str(data), str(spec), str(out)], check=True)
    quality = json.loads((out / "quality.json").read_text(encoding="utf-8")); rows = list(csv.DictReader((out / "clean.csv").open(encoding="utf-8")))
    assert quality["input_rows"] == 4 and quality["output_rows"] == 3 and quality["dropped_duplicate_rows"] == 1
    assert rows[1]["value"] == "" and rows[2]["value"] == "" and quality["imputation_performed"] is False
print("PASS synthetic non-imputation, invalid rejection, duplicate accounting, and report reconciliation")

