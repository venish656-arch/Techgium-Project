"""Numerical comparisons with frozen M4B labels."""
from collections import Counter
from statistics import mean
from t3.matcher import match_interfaces
from ..dataset import require
from .scoring import (ABLATIONS, WEIGHTS, evaluate, masked, summarize, classify,
                      solve, available)

ELIG = [x/100 for x in range(30,76,5)]
AUTO = [x/100 for x in range(50,101,5)]


def parity(pool):
    for _,key,a,_,fs,_ in pool:
        actual = solve(a.interfaces,fs)
        predicted = [(r["interface"],r["function"],r["score"],r["status"]) for r in actual]
        expected = [(m.interface_id,m.function_id,m.score,m.status)
                    for m in match_interfaces(a.interfaces,fs)]
        require(predicted==expected,key)


def stability(comparisons):
    total = sum(r["A4_correct"]-r["A3_correct"] for r in comparisons)
    def paired(group):
        g,h = (sum(r[k+"_correct"] for r in group) for k in ("A3","A4"))
        return dict(greedy=g,hungarian=h,gain=h-g,
                    objective_delta=sum(r["A4_units"]-r["A3_units"] for r in group)/10000,
                    omitted_gap_pp=100*(total-h+g)/(5*(len(comparisons)-len(group))))
    arch = [dict(scenario=r["scenario"],architecture=r["architecture"],
                 domain=r["architecture"].split("-")[1],**paired([r])) for r in comparisons]
    scenarios = [dict(scenario=d,**paired([r for r in comparisons if r["scenario"]==d]))
                 for d in sorted({r["scenario"] for r in comparisons})]
    return arch,scenarios


def numerical(pool,tables,seed):
    parity(pool)
    out = {}
    baseline = evaluate(pool)
    for group,configs,prefix in [("ablation",ABLATIONS,"E"),("weight_sensitivity",WEIGHTS,"W")]:
        overall,parts = [],[]
        for idx,w in enumerate(configs):
            rows = baseline if not idx else evaluate(pool,weights=w)
            for scope in ["all",*(f"D{i}" for i in range(1,7))]:
                def select(data):
                    return [r for r in data if scope=="all" or r["scenario"]==scope]
                ref = summarize(select(baseline))
                m = summarize(select(rows),config=prefix+str(idx),scenario=scope,weights=str(w))
                for k in ("accuracy","precision","recall","f1","auto_precision","coverage",
                          "review_rate","unmatched_rate"):
                    m[k+"_effect_pp"] = (100*(ref[k]-m[k])
                                          if None not in (ref[k],m[k]) else None)
                (overall if scope=="all" else parts).append(m)
        out[group+"_by_scenario"] = parts
        out["ablation_results" if prefix=="E" else group] = overall

    missing,removal,errors,masks = [],[],[],[]
    def run_missing(data,scope,dest,**extra):
        for method in ("M0","M1","M2"):
            rows = evaluate(data,strategy=method)
            tags = dict(scope=scope,strategy=method,**extra)
            dest.append(summarize(rows,**tags))
            for r in rows:
                if not r["correct"]:
                    errors.append(dict(seed=None,level=None,realized=None,**r)|tags)
    run_missing(pool,"all",missing)
    run_missing([p for p in pool if p[0]=="D4"],"D4",missing)
    # Use clean D1/D2 and D6 to include true nulls in the controlled challenge.
    subset = [p for p in pool if p[0] in ("D1","D2","D6")]
    require(all(all(available(i)) for p in subset for i in p[2].interfaces),"incomplete inputs")
    for s in range(seed,seed+5):
        for level in (0,.25,.5,.75,1):
            copies,mask,n = masked(subset,s,level)
            masks.append(dict(seed=s,level=level,slots=n,removed="|".join(mask)))
            run_missing(copies,"controlled",removal,seed=s,level=level,realized=len(mask)/n)
    out.update(missing_metadata_results=missing,metadata_removal_results=removal,
               metadata_strategy_errors=errors,metadata_masks=masks)
    out["eligibility_threshold_results"] = [
        summarize(evaluate(pool,eligibility=x),threshold=x) for x in ELIG]
    auto = []
    for t in AUTO:
        rows = [dict(r,status=classify(r["score"],r["evidence"],t,"M0")) for r in baseline]
        auto.append(summarize(rows,threshold=t))
    require(all(a["automatic"]>=b["automatic"] for a,b in zip(auto,auto[1:])),"coverage")
    out["automatic_threshold_results"] = auto
    out["precision_coverage_results"] = [{k:r[k] for k in
        ("threshold","automatic","correct_auto","wrong_auto","coverage","auto_precision")} for r in auto]
    out["architecture_stability"],out["scenario_stability"] = stability(tables["assignment_comparison"])
    bad = [r for r in tables["predictions"] if r["algorithm"]=="A4" and not r["correct"]]
    counts = Counter((r["decision"],r["status"]) for r in bad)
    require(sum(counts.values())==summarize(baseline)["errors"],"error accounting")
    out["error_breakdown"] = [dict(category=k,status=s,count=v) for (k,s),v in sorted(counts.items())]
    out["representative_errors"] = bad
    return out
