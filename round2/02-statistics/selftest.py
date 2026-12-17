import csv, json, subprocess, sys, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as td:
    p=Path(td); rows=[("A",1),("A",2),("A",3),("A",4),("B",5),("B",6),("B",7),("B",8)]
    with (p/"x.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["group","value"]); w.writerows(rows)
    plan={"question":"synthetic","outcome":"value","group":"group","design":"independent","unit":"a.u.","alpha":.05,"confidence":.95,"duplicate_policy":"keep","outlier_policy":"report_only","seed":7}
    (p/"plan.json").write_text(json.dumps(plan),encoding="utf-8")
    subprocess.run([sys.executable,str(Path(__file__).with_name("analyze.py")),str(p/"x.csv"),str(p/"plan.json"),str(p/"out")],check=True)
    r=json.loads((p/"out/statistics.json").read_text()); a=json.loads((p/"out/data_audit.json").read_text())
    assert r["analysis"]["n_complete"]==8 and r["analysis"]["effect"]["estimate"]<0
    assert len(r["analysis"]["confidence_interval"])==2
    assert a["rows_loaded"]==8 and a["outlier_policy"]=="report_only"
print("PASS synthetic counts, effect evidence, and non-deleting outlier policy")

