import json,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    p=Path(td); cfg={"required_svg_ids":["panel-root"],"protected_counts":{"a":{"circle":2}},"palette":{"text":"#111111"}}
    (p/"c.json").write_text(json.dumps(cfg)); (p/"a.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><g id="panel-root"><circle/><circle/><text>Stage A</text></g></svg>')
    subprocess.run([sys.executable,str(Path(__file__).with_name("audit_series.py")),str(p/"c.json"),str(p/"r.json"),str(p/"a.svg")],check=True)
    r=json.loads((p/"r.json").read_text()); assert r["all_pass"] and r["files"][0]["element_counts"]["circle"]==2
print("PASS synthetic protected count, stable SVG ID, text extraction, and hash audit")

