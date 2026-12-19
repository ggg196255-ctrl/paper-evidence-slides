#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, unicodedata
from pathlib import Path
from xml.etree import ElementTree as ET

def norm(s): return " ".join(unicodedata.normalize("NFC",s or "").split())
def sha_bytes(b): return hashlib.sha256(b).hexdigest()
def by_id(root, governed, duplicates):
    ids = {}
    for element in root.iter():
        key = element.get("id")
        if not key:
            continue
        if key in governed and key in ids:
            duplicates.add(key)
        ids[key] = element
    for key in duplicates:
        ids.pop(key)
    return ids
def text(e): return norm(" ".join(e.itertext()))
def subtree_hash(e): return sha_bytes(ET.tostring(e,encoding="utf-8"))

def main():
    p=argparse.ArgumentParser(); p.add_argument("spec"); p.add_argument("output_svg"); p.add_argument("report"); p.add_argument("--source"); a=p.parse_args()
    spec=json.loads(Path(a.spec).read_text(encoding="utf-8")); outroot=ET.parse(a.output_svg).getroot()
    governed = {item["id"] for item in spec.get("labels", [])}
    governed.update(spec.get("protected_svg_ids", []))
    out_dup, src_dup = set(), set()
    outids = by_id(outroot, governed, out_dup)
    missing_ids=[x for x in spec.get("required_svg_ids",[]) if x not in outids and x not in out_dup]; label_rows=[]; ok=not missing_ids
    for item in spec.get("labels",[]):
        e=outids.get(item["id"]); actual=text(e) if e is not None else None; expected=norm(item["expected"])
        forbidden=[t for t in item.get("forbidden_tokens",[]) if norm(t) and norm(t) in (actual or "")]
        missing_tokens=[t for t in item.get("required_tokens",[]) if norm(t) not in (actual or "")]
        passed=e is not None and actual==expected and not forbidden and not missing_tokens; ok &= passed
        label_rows.append({"id":item["id"],"expected":expected,"actual":actual,"forbidden_present":forbidden,"required_missing":missing_tokens,"pass":passed})
    protected=[]
    if a.source:
        srcids=by_id(ET.parse(a.source).getroot(), governed, src_dup)
        for pid in spec.get("protected_svg_ids",[]):
            present=pid in srcids and pid in outids; before=subtree_hash(srcids[pid]) if pid in srcids else None; after=subtree_hash(outids[pid]) if pid in outids else None
            passed=present and before==after; ok &= passed
            protected.append({"id":pid,"source_sha256":before,"output_sha256":after,"pass":passed})
    elif spec.get("protected_svg_ids"):
        ok=False; protected=[{"id":x,"pass":False,"reason":"source SVG not supplied to audit"} for x in spec["protected_svg_ids"]]
    ok = ok and not (out_dup or src_dup)
    report={"duplicate_ids":{"source":sorted(src_dup),"output":sorted(out_dup)},"all_pass":bool(ok),"target_language":spec.get("target_language"),"output_svg_sha256":sha_bytes(Path(a.output_svg).read_bytes()),
            "missing_required_ids":missing_ids,"labels":label_rows,"protected_subtrees":protected,
            "note":"Exact text/structure audit; rendered overlap and glyph inspection remain mandatory."}
    Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if not ok: raise SystemExit(2)
if __name__=="__main__": main()

