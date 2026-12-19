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

def validate_links(m):
    upstream = {"case": m["case_input_sha256"]}
    if digest(m["case_input"]) != upstream["case"]:
        raise ValueError("case input changed")
    previous = "case"
    accepted = True
    for index, row in enumerate(m["stages"]):
        stage = row["stage"]
        if index >= len(ORDER) or stage != ORDER[index] or not accepted:
            raise ValueError(f"{stage}: invalid stage order or predecessor status")
        for field in ("input", "output", "audit"):
            if digest(row[field]) != row[field + "_sha256"]:
                raise ValueError(f"{stage}: {field} changed")
        audit = json.loads(Path(row["audit"]).read_text(encoding="utf-8"))
        if audit.get("status") != row["status"]:
            raise ValueError(f"{stage}: audit status mismatch")
        links = audit.get("predecessors", [{"stage": previous, "input": row["input"]}])
        if not isinstance(links, list) or not links:
            raise ValueError(f"{stage}: expected predecessor list")
        bound = set()
        sources = set()
        for link in links:
            parent = link["stage"]
            if parent not in upstream:
                raise ValueError(f"{stage}: unknown predecessor {parent}")
            actual = digest(link["input"])
            expected = upstream[parent]
            if "transform" in link:
                tr = link["transform"]
                if not (isinstance(tr, dict) and isinstance(tr.get("method"), str)
                        and tr["method"].strip() and tr.get("from_sha256") == expected
                        and tr.get("to_sha256") == actual):
                    raise ValueError(f"{stage}: invalid transform for {parent}")
            elif actual != expected:
                raise ValueError(f"{stage}: input differs from {parent} output")
            bound.add(actual)
            sources.add(parent)
        if previous not in sources or row["input_sha256"] not in bound:
            raise ValueError(f"{stage}: missing immediate predecessor or unbound primary input")
        upstream[stage] = row["output_sha256"]
        previous = stage
        accepted = row["status"] == "ok"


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
    validate_links(m)
    save(manifest,m)

def verify(manifest):
    m=json.loads(Path(manifest).read_text(encoding="utf-8")); errors=[]
    seen = [row.get("stage") for row in m["stages"]]
    try:
        validate_links(m)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors.append(str(exc))
    result={"valid":not errors,"completed_stages":seen,"complete":not errors and seen==ORDER and all(s["status"]=="ok" for s in m["stages"]),"errors":errors}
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

