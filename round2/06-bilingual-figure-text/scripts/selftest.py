import json,subprocess,sys,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    src='<svg xmlns="http://www.w3.org/2000/svg"><g id="protected"><circle cx="2" cy="2" r="1"/></g><text id="lab">Glocose</text></svg>'
    out='<svg xmlns="http://www.w3.org/2000/svg"><g id="protected"><circle cx="2" cy="2" r="1"/></g><text id="lab">Glucose / 葡萄糖</text></svg>'
    (p/"s.svg").write_text(src,encoding="utf-8"); (p/"o.svg").write_text(out,encoding="utf-8")
    spec={"target_language":"bilingual","required_svg_ids":["lab","protected"],"protected_svg_ids":["protected"],"labels":[{"id":"lab","expected":"Glucose / 葡萄糖","required_tokens":["Glucose","葡萄糖"],"forbidden_tokens":["Glocose"]}]}
    (p/"l.json").write_text(json.dumps(spec,ensure_ascii=False),encoding="utf-8")
    subprocess.run([sys.executable,str(Path(__file__).with_name("label_audit.py")),str(p/"l.json"),str(p/"o.svg"),str(p/"r.json"),"--source",str(p/"s.svg")],check=True)
    r=json.loads((p/"r.json").read_text(encoding="utf-8")); assert r["all_pass"] and r["labels"][0]["pass"] and r["protected_subtrees"][0]["pass"]
print("PASS exact bilingual text, forbidden typo removal, required tokens, and protected subtree identity")

