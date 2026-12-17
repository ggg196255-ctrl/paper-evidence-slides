import json,subprocess,sys,tempfile
from pathlib import Path
tool=str(Path(__file__).with_name("workflow_guard.py"))
with tempfile.TemporaryDirectory() as td:
    p=Path(td); (p/"case.json").write_text('{"case_id":"synthetic"}')
    subprocess.run([sys.executable,tool,"init",str(p/"case.json"),str(p/"m.json")],check=True)
    previous=p/"case.json"
    for stage in ["inventory","align"]:
        out=p/f"{stage}.txt"; out.write_text(stage)
        audit=p/f"{stage}.json"; audit.write_text(json.dumps({"status":"ok"}))
        subprocess.run([sys.executable,tool,"record",str(p/"m.json"),stage,str(previous),str(out),str(audit),"ok"],check=True)
        previous=out
    r=subprocess.run([sys.executable,tool,"verify",str(p/"m.json")],check=True,capture_output=True,text=True)
    assert json.loads(r.stdout)["valid"] and json.loads(r.stdout)["completed_stages"]==["inventory","align"]
print("PASS ordered stage recording, artifact hashing, and partial-prefix verification")

