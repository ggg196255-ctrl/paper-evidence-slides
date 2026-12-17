#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from pathlib import Path

ORDER=["inventory","align","clean","analyze","visualize","report"]

def digest(p):
    p=Path(p); h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    return h.hexdigest()

def save(path,obj): Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8")

def init(case, manifest):
    c=Path(case); obj={"schema_version":1,"case_input":str(c),"case_input_sha256":digest(c),"created_utc":datetime.now(timezone.utc).isoformat(),"stages":[]}
    save(manifest,obj)

def record(manifest,stage,inp,out,audit,status):
    if stage not in ORDER: raise ValueError(f"stage must be one of {ORDER}")
    if status not in {"ok","partial","blocked"}: raise ValueError("status must be ok, partial, or blocked")
    m=json.loads(Path(manifest).read_text(encoding="utf-8")); done=[s["stage"] for s in m["stages"]]
    idx=ORDER.index(stage)
    if stage in done: raise ValueError("stage already recorded; create a new manifest revision")
    if idx and ORDER[idx-1] not in done: raise ValueError("previous stage missing")
    if idx and next(s for s in m["stages"] if s["stage"]==ORDER[idx-1])["status"]!="ok": raise ValueError("previous stage not accepted")
    paths={"input":inp,"output":out,"audit":audit}
    for label,p in paths.items():
        if not Path(p).is_file(): raise FileNotFoundError(f"{label}: {p}")
    aj=json.loads(Path(audit).read_text(encoding="utf-8"))
    if aj.get("status")!=status: raise ValueError("audit status disagrees with record status")
    m["stages"].append({"stage":stage,"status":status,"input":inp,"input_sha256":digest(inp),"output":out,"output_sha256":digest(out),"audit":audit,"audit_sha256":digest(audit)})
    save(manifest,m)

def verify(manifest):
    m=json.loads(Path(manifest).read_text(encoding="utf-8")); errors=[]
    if digest(m["case_input"])!=m["case_input_sha256"]: errors.append("case input hash changed")
    seen=[]
    for s in m["stages"]:
        seen.append(s["stage"])
        for k in ["input","output","audit"]:
            p=s[k]; expected=s[k+"_sha256"]
            if not Path(p).is_file() or digest(p)!=expected: errors.append(f"{s['stage']} {k} missing or changed")
    if seen!=ORDER[:len(seen)]: errors.append("stages are not a contiguous ordered prefix")
    result={"valid":not errors,"completed_stages":seen,"complete":seen==ORDER and all(s["status"]=="ok" for s in m["stages"]),"errors":errors}
    print(json.dumps(result,ensure_ascii=False))
    return 0 if not errors else 2

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("init"); a.add_argument("case"); a.add_argument("manifest")
    r=sub.add_parser("record"); r.add_argument("manifest"); r.add_argument("stage"); r.add_argument("input"); r.add_argument("output"); r.add_argument("audit"); r.add_argument("status")
    v=sub.add_parser("verify"); v.add_argument("manifest")
    x=p.parse_args()
    if x.cmd=="init": init(x.case,x.manifest)
    elif x.cmd=="record": record(x.manifest,x.stage,x.input,x.output,x.audit,x.status)
    else: sys.exit(verify(x.manifest))

if __name__=="__main__": main()

