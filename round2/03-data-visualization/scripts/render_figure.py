#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, platform
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PALETTE=["#0072B2","#D55E00","#009E73","#CC79A7","#E69F00","#56B4E9","#000000","#F0E442"]

def sha(path):
    h=hashlib.sha256(); h.update(path.read_bytes()); return h.hexdigest()

def label(name, unit): return f"{name} ({unit})" if unit and unit!="unknown" else name

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("data"); ap.add_argument("spec"); ap.add_argument("outdir"); a=ap.parse_args()
    src,specp,out=Path(a.data),Path(a.spec),Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(specp.read_text(encoding="utf-8")); df=pd.read_csv(src)
    kind=spec["kind"]; x=spec.get("x"); y=spec.get("y"); hue=spec.get("hue")
    needed=[c for c in [x,y,hue] if c]
    missing=[c for c in needed if c not in df.columns]
    if missing: raise KeyError(f"missing columns: {missing}")
    plot=df[needed].copy()
    for c in [x,y]:
        if c and (kind!="box_points" or c==y): plot[c]=pd.to_numeric(plot[c],errors="coerce")
    before=len(plot); plot=plot.dropna(); dropped=before-len(plot)
    if not len(plot): raise ValueError("no complete rows to plot")
    plt.rcParams.update({"font.size":9,"axes.titlesize":11,"axes.labelsize":10,"svg.fonttype":"none","axes.linewidth":0.8})
    fig,ax=plt.subplots(figsize=(float(spec.get("width_in",7)),float(spec.get("height_in",4.6))))
    groups=[(None,plot)] if not hue else list(plot.groupby(hue,sort=False))
    if len(groups)>len(PALETTE): raise ValueError("too many groups for verified palette")
    if kind=="scatter":
        for i,(g,d) in enumerate(groups): ax.scatter(d[x],d[y],s=24,alpha=.78,color=PALETTE[i],edgecolor="white",linewidth=.35,label=str(g) if hue else None)
    elif kind=="box_points" and hue:
        cats = list(pd.unique(plot[x]))
        rng = np.random.default_rng(int(spec.get("seed", 20261217)))
        step = .8 / len(groups)
        counts = []
        handles, labels = [], []
        for j, (level, subset) in enumerate(groups):
            color = PALETTE[j]
            for i, cat in enumerate(cats):
                values = subset.loc[subset[x] == cat, y].to_numpy(float)
                if not len(values):
                    continue
                center = i + (j - (len(groups)-1)/2) * step
                box = ax.boxplot([values], positions=[center], widths=.65*step,
                                 showfliers=False, patch_artist=True, manage_ticks=False,
                                 boxprops={"facecolor":"white", "edgecolor":color},
                                 medianprops={"color":"black"})
                box["boxes"][0].set_gid(f"box-{i}-{j}")
                jitter = rng.uniform(-.2, .2, len(values)) * step
                points = ax.scatter(center+jitter, values, s=20, alpha=.72, color=color,
                           edgecolor="white", linewidth=.3)
                if len(handles) == j:
                    handles.append(points)
                    labels.append(str(level))
                counts.append({"x":str(cat), "hue":str(level), "n":len(values)})
        ax.set_xticks(range(len(cats)), [str(cat) for cat in cats])
    elif kind=="box_points":
        cats=list(pd.unique(plot[x])); arrays=[plot.loc[plot[x]==c,y].to_numpy(float) for c in cats]
        ax.boxplot(arrays,positions=range(len(cats)),widths=.48,showfliers=False,patch_artist=True,boxprops={"facecolor":"white"},medianprops={"color":"black"})
        rng=np.random.default_rng(int(spec.get("seed",20261217)))
        for i,a0 in enumerate(arrays): ax.scatter(i+rng.uniform(-.14,.14,len(a0)),a0,s=20,alpha=.72,color=PALETTE[i%len(PALETTE)],edgecolor="white",linewidth=.3)
        ax.set_xticks(range(len(cats)),[str(c) for c in cats])
    elif kind=="histogram":
        col=x or y
        for i,(g,d) in enumerate(groups): ax.hist(d[col],bins="fd",histtype="step",linewidth=1.4,color=PALETTE[i],label=str(g) if hue else None)
        x=col; y=None
    elif kind=="line":
        for i,(g,d) in enumerate(groups):
            d=d.sort_values(x); ax.plot(d[x],d[y],marker="o",markersize=3.5,linewidth=1.2,color=PALETTE[i],label=str(g) if hue else None)
    else: raise ValueError("unsupported kind")
    if spec.get("scale")=="log":
        if y and (plot[y]<=0).any(): raise ValueError("log y requested with nonpositive values")
        if y: ax.set_yscale("log")
    elif spec.get("scale","linear")!="linear": raise ValueError("scale must be linear or log")
    ax.set_xlabel(label(spec.get("x_label",x or "Value"),spec.get("x_unit")))
    ax.set_ylabel(label(spec.get("y_label",y or "Count"),spec.get("y_unit")))
    ax.set_title(spec.get("title",""),loc="left",fontweight="bold")
    if kind == "box_points" and hue:
        # Older Matplotlib filters even explicit labels starting with "_".
        safe = [f"group {i}" if name.startswith("_") else name for i, name in enumerate(labels)]
        legend = ax.legend(handles=handles, labels=safe, title=spec.get("hue_label", hue), frameon=False)
        for text, name in zip(legend.get_texts(), labels):
            text.set_text(name)
    elif hue: ax.legend(title=spec.get("hue_label",hue),frameon=False)
    ax.spines[["top","right"]].set_visible(False); ax.grid(axis="y",color="#D9D9D9",linewidth=.5,alpha=.7); fig.tight_layout()
    dpi=int(spec.get("dpi",300)); fig.savefig(out/"figure.svg",format="svg",bbox_inches="tight"); fig.savefig(out/"figure.png",dpi=dpi,bbox_inches="tight"); plt.close(fig)
    plot.to_csv(out/"plot_data.csv",index=False)
    caption=spec.get("caption") or f"{kind} of {', '.join(needed)}; n={len(plot)} complete rows; {dropped} rows omitted for missing plotted fields."
    (out/"caption.txt").write_text(caption+"\n",encoding="utf-8")
    audit={"source":str(src),"source_sha256":sha(src),"rows_source":len(df),"rows_plotted":len(plot),"rows_missing_plotted_fields":dropped,
           "kind":kind,"fields":needed,"units":{"x":spec.get("x_unit","unknown"),"y":spec.get("y_unit","unknown")},
           "svg_sha256":sha(out/"figure.svg"),"png_sha256":sha(out/"figure.png"),"dpi_requested":dpi,
           "editable_text":True,"palette":"Okabe-Ito","versions":{"python":platform.python_version(),"pandas":pd.__version__,"matplotlib":matplotlib.__version__}}
    if kind == "box_points" and hue:
        audit["box_groups"] = counts
    (out/"visual_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__": main()

