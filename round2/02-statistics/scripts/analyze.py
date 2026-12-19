#!/usr/bin/env python3
"""Auditable independent-group/correlation analysis; no prepared case answers."""
from __future__ import annotations

import argparse, hashlib, json, math, platform, sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def finite(x):
    return np.asarray(pd.to_numeric(pd.Series(x), errors="coerce").dropna(), dtype=float)


def describe(x):
    a = finite(x)
    if not len(a):
        return {"n": 0}
    q1, med, q3 = np.quantile(a, [0.25, 0.5, 0.75])
    return {"n": int(len(a)), "mean": float(np.mean(a)), "sd": float(np.std(a, ddof=1)) if len(a)>1 else None,
            "median": float(med), "q1": float(q1), "q3": float(q3), "iqr": float(q3-q1),
            "min": float(np.min(a)), "max": float(np.max(a))}


def shapiro(x):
    a = finite(x)
    if len(a) < 3:
        return {"status": "insufficient", "n": int(len(a))}
    sample = a if len(a) <= 5000 else a[:5000]
    w, p = stats.shapiro(sample)
    return {"status": "ok", "n_tested": int(len(sample)), "W": float(w), "p": float(p),
            "note": "first 5000 rows used" if len(a)>5000 else None}


def bootstrap_one(values, fn, confidence, seed, reps=4000):
    a = np.asarray(values)
    rng = np.random.default_rng(seed)
    sims = [fn(a[rng.integers(0, len(a), len(a))]) for _ in range(reps)]
    sims = [v for v in sims if np.isfinite(v)]
    if not sims: raise ValueError("bootstrap statistic was undefined in every resample")
    tail = (1-confidence)/2
    return [float(np.quantile(sims, tail)), float(np.quantile(sims, 1-tail))]


def bootstrap_two(a, b, fn, confidence, seed, reps=4000):
    a, b = np.asarray(a), np.asarray(b)
    rng = np.random.default_rng(seed)
    sims=[]
    for _ in range(reps):
        aa=a[rng.integers(0,len(a),len(a))]; bb=b[rng.integers(0,len(b),len(b))]
        sims.append(fn(aa,bb))
    sims = [v for v in sims if np.isfinite(v)]
    if not sims: raise ValueError("bootstrap statistic was undefined in every resample")
    tail=(1-confidence)/2
    return [float(np.quantile(sims,tail)),float(np.quantile(sims,1-tail))]


def hedges_g(a, b):
    n1, n2 = len(a), len(b)
    pooled = math.sqrt(((n1-1)*np.var(a, ddof=1)+(n2-1)*np.var(b, ddof=1))/(n1+n2-2))
    if pooled == 0: return None
    d = (np.mean(a)-np.mean(b))/pooled
    return float(d*(1-3/(4*(n1+n2)-9)))


def load_source(path, plan):
    if path.suffix.lower() in {".sqlite", ".sqlite3", ".db"}:
        query = plan.get("sqlite_query")
        if not query or not query.lstrip().lower().startswith("select") or ";" in query.rstrip(";"):
            raise ValueError("sqlite_query must be one read-only SELECT statement")
        uri = f"file:{path.as_posix()}?mode=ro"
        with sqlite3.connect(uri, uri=True) as con:
            return pd.read_sql_query(query, con), query
    return pd.read_csv(path, na_values=plan.get("missing_tokens", []), keep_default_na=True), None


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("source"); ap.add_argument("plan"); ap.add_argument("outdir"); args=ap.parse_args()
    src, plan_path, out = Path(args.source), Path(args.plan), Path(args.outdir); out.mkdir(parents=True, exist_ok=True)
    plan=json.loads(plan_path.read_text(encoding="utf-8")); df, query=load_source(src, plan)
    raw_rows=len(df); exact_dupes=int(df.duplicated().sum())
    if plan.get("duplicate_policy","keep") == "drop_exact": df=df.drop_duplicates().copy()
    elif plan.get("duplicate_policy","keep") != "keep": raise ValueError("unknown duplicate_policy")
    outcome=plan["outcome"]
    if outcome not in df: raise KeyError(f"missing outcome: {outcome}")
    df[outcome]=pd.to_numeric(df[outcome], errors="coerce")
    clean=df.copy(); clean.to_csv(out/"analysis_data.csv", index=False)
    x=finite(clean[outcome]); q1,q3=(np.quantile(x,[.25,.75]) if len(x) else [np.nan,np.nan]); iqr=q3-q1
    flags=int(((clean[outcome] < q1-1.5*iqr)|(clean[outcome] > q3+1.5*iqr)).sum()) if len(x) else 0
    audit={"source":str(src),"source_sha256":sha256(src),"query":query,"rows_loaded":raw_rows,"rows_analysis_table":len(clean),
           "columns":list(clean.columns),"missing_by_column":{k:int(v) for k,v in clean.isna().sum().items()},
           "exact_duplicate_rows":exact_dupes,"duplicate_policy":plan.get("duplicate_policy","keep"),
           "outcome_iqr_flags":flags,"outlier_policy":"report_only","unit":plan.get("unit","unknown")}
    result={"question":plan.get("question"),"outcome":outcome,"unit":plan.get("unit","unknown"),
            "alpha":float(plan.get("alpha",.05)),"confidence":float(plan.get("confidence",.95)),
            "descriptive_overall":describe(clean[outcome]),"analysis":None,
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"scipy":scipy.__version__}}
    alpha=result["alpha"]; conf=result["confidence"]; seed=int(plan.get("seed",20261217))
    group=plan.get("group"); predictor=plan.get("predictor")
    if group:
        if plan.get("design") != "independent": raise ValueError("helper supports only independent groups")
        if group not in clean: raise KeyError(f"missing group: {group}")
        part=clean[[group,outcome]].dropna(); levels=list(pd.unique(part[group]))
        arrays=[finite(part.loc[part[group]==g,outcome]) for g in levels]
        desc={str(g):describe(a) for g,a in zip(levels,arrays)}; normals={str(g):shapiro(a) for g,a in zip(levels,arrays)}
        if any(len(a)<2 for a in arrays): raise ValueError("each group needs at least two complete observations")
        levene=stats.levene(*arrays, center="median")
        normal_ok=all(v.get("p",0)>=alpha for v in normals.values())
        if len(arrays)==2 and normal_ok:
            test=stats.ttest_ind(arrays[0],arrays[1],equal_var=False); method="Welch independent t-test"
            effect={"name":"Hedges g (first minus second)","estimate":hedges_g(arrays[0],arrays[1])}
            ci=bootstrap_two(arrays[0],arrays[1],lambda aa,bb: np.mean(aa)-np.mean(bb),conf,seed)
            stat={"statistic":float(test.statistic),"p":float(test.pvalue),"df":float(test.df)}
        elif len(arrays)==2:
            test=stats.mannwhitneyu(arrays[0],arrays[1],alternative="two-sided"); method="Mann-Whitney U"
            rbc=2*float(test.statistic)/(len(arrays[0])*len(arrays[1]))-1
            def rb(aa,bb):
                u=stats.mannwhitneyu(aa,bb,alternative="two-sided").statistic
                return 2*float(u)/(len(aa)*len(bb))-1
            effect={"name":"rank-biserial correlation (first minus second)","estimate":rbc}; ci=bootstrap_two(arrays[0],arrays[1],rb,conf,seed)
            stat={"statistic":float(test.statistic),"p":float(test.pvalue),"df":None}
        elif normal_ok:
            test=stats.f_oneway(*arrays); method="one-way ANOVA"
            grand=np.mean(np.concatenate(arrays)); ssb=sum(len(a)*(np.mean(a)-grand)**2 for a in arrays); sst=sum(((a-grand)**2).sum() for a in arrays)
            effect={"name":"eta squared","estimate":float(ssb/sst) if sst else None}; ci=None
            stat={"statistic":float(test.statistic),"p":float(test.pvalue),"df":[len(arrays)-1,len(part)-len(arrays)]}
        else:
            test=stats.kruskal(*arrays); method="Kruskal-Wallis"
            effect={"name":"epsilon squared","estimate":float((test.statistic-len(arrays)+1)/(len(part)-len(arrays))) if len(part)>len(arrays) else None}; ci=None
            stat={"statistic":float(test.statistic),"p":float(test.pvalue),"df":len(arrays)-1}
        result["analysis"]={"kind":"group_comparison","group":group,"levels":[str(x) for x in levels],"n_complete":len(part),
                            "descriptive_by_group":desc,"normality":normals,"levene_median":{"statistic":float(levene.statistic),"p":float(levene.pvalue)},
                            "method":method,"test":stat,"effect":effect,"confidence_interval":ci,"decision":("reject" if stat["p"]<alpha else "do_not_reject")}
        if len(arrays)==2 and normal_ok:
            effect["unit"] = "dimensionless"
            result["analysis"].update({
                "mean_difference": float(np.mean(arrays[0]) - np.mean(arrays[1])),
                "ci_estimand": "mean difference (first minus second)",
                "ci_unit": result["unit"],
            })
    elif predictor:
        if predictor not in clean: raise KeyError(f"missing predictor: {predictor}")
        part=clean[[predictor,outcome]].apply(pd.to_numeric,errors="coerce").dropna(); a=finite(part[predictor]); b=finite(part[outcome])
        if len(part)<3: raise ValueError("correlation needs at least three complete pairs")
        normal=shapiro(a).get("p",0)>=alpha and shapiro(b).get("p",0)>=alpha
        test=stats.pearsonr(a,b) if normal else stats.spearmanr(a,b); method="Pearson correlation" if normal else "Spearman correlation"
        def corr(z):
            aa=z[:,0]; bb=z[:,1]
            return (stats.pearsonr(aa,bb).statistic if normal else stats.spearmanr(aa,bb).statistic)
        ci=bootstrap_one(np.column_stack([a,b]),corr,conf,seed)
        result["analysis"]={"kind":"correlation","predictor":predictor,"n_complete":len(part),"method":method,
                            "estimate":float(test.statistic),"confidence_interval":ci,"p":float(test.pvalue),"decision":("reject" if test.pvalue<alpha else "do_not_reject")}
    (out/"data_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"statistics.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__": main()

