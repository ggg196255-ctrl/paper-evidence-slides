#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
from xml.etree import ElementTree as ET

def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def local(tag): return tag.split("}")[-1]

def main():
    p=argparse.ArgumentParser(); p.add_argument("config"); p.add_argument("report"); p.add_argument("svgs",nargs="+"); a=p.parse_args()
    cfg=json.loads(Path(a.config).read_text(encoding="utf-8")); rows=[]; all_ok=True
    for name in a.svgs:
        path=Path(name); root=ET.parse(path).getroot(); els=list(root.iter()); ids={e.get("id") for e in els if e.get("id")}
        counts={k:sum(local(e.tag)==k for e in els) for k in ["g","use","path","rect","circle","ellipse","line","polyline","polygon","text","image"]}
        text=" ".join("".join(e.itertext()).strip() for e in els if local(e.tag)=="text")
        styles=" ".join((e.get("style") or "")+" "+(e.get("fill") or "")+" "+(e.get("stroke") or "") for e in els)
        missing_ids=[x for x in cfg.get("required_svg_ids",[]) if x not in ids]
        protected=cfg.get("protected_counts",{}).get(path.stem,{})
        count_mismatch={k:{"required":v,"measured":counts.get(k,0)} for k,v in protected.items() if counts.get(k,0)!=v}
        palette=[v.lower() for v in cfg.get("palette",{}).values() if isinstance(v,str) and v.startswith("#")]
        used=sorted(set(x.lower() for x in re.findall(r"#[0-9A-Fa-f]{6}",styles)))
        ok=not missing_ids and not count_mismatch; all_ok &= ok
        rows.append({"file":str(path),"sha256":h(path),"element_counts":counts,"text":text,"missing_required_ids":missing_ids,"protected_count_mismatch":count_mismatch,"colors_used":used,"configured_palette":palette,"pass":ok})
    report={"all_pass":all_ok,"config_sha256":h(a.config),"files":rows,"note":"Structural audit; visual/scientific inspection remains mandatory."}
    Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if not all_ok: raise SystemExit(2)
if __name__=="__main__": main()

