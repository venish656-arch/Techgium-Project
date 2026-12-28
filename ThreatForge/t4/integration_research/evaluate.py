"""Generate public adapter evidence and independent software test records."""
import csv
import hashlib
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from shared.models import check_plan, check_results
from .scenarios import scenarios, workload
from .study import (inputs, pipeline, semantic, describe, relation, containment,
                    negatives, t3, t4, SEED, RELATIONS)

T4 = Path(__file__).resolve().parents[1]
ROOT = T4.parents[2]/"ThreatForge-Research-Results"/"M8"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(file, value):
    file.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf8", newline="\n")


def write(path, rows):
    def cell(v):
        if isinstance(v,(dict,list)):
            return json.dumps(v,ensure_ascii=False)
        if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@")):
            return "'"+v
        return v
    with path.open("w",encoding="utf8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({k:cell(v) for k,v in r.items()} for r in rows)


def inventory(out):
    file = out/"manifests/integration_manifest.json"
    m = json.loads(file.read_bytes())
    m["files"] = {p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob("*"))
                  if p.is_file() and p!=file}
    save(file,m)


def timings():
    samples, stats = [], []
    for size in (1,2,5,10,25,50):
        a,src = workload(size)
        p,r = pipeline(a,src)
        context = dict(interfaces=size, files=len(src), functions=len(p.functions),
                       mappings=len(p.mappings), reviews=len(p.threats), cases=len(p.cases),
                       source_bytes=sum(len(s.text.encode()) for s in src))
        for stage,fn in dict(T3=lambda:t3.analyze(a,src), Plan=lambda:check_plan(a,src,p),
                             T4=lambda:t4.validate(p), Results=lambda:check_results(p,r),
                             Pipeline=lambda:pipeline(a,src)).items():
            for _ in range(3):
                fn()
            values = []
            for j in range(30):
                start = perf_counter_ns()
                fn()
                ns = perf_counter_ns()-start
                samples.append(dict(**context,stage=stage,trial=j+1,ns=ns))
                values.append(ns/1e6)
            stats.append(dict(**context,stage=stage,n=len(values),median=median(values),
                              p95=sorted(values)[28],minimum=min(values),maximum=max(values)))
    return samples,stats


def aggregate(runs, relations, errors, failed):
    sums = Counter()
    for item in runs.values():
        sums.update({k:v for k,v in item["counts"].items() if type(v) is int})
    def score(a,b):
        return [a,b,a/b if b else None]
    def group(names):
        eligible = [x for x in relations if x["relation"] in names and x["state"]!="NA"]
        return score(sum(x["state"]=="PASS" for x in eligible),len(eligible))
    controlled = [x for x in errors if x["expected"]=="ERROR"]
    return dict(completion=score(len(runs),len(runs)+len(failed)),
                contract=score(sum(x["contract"] for x in runs.values()),len(runs)),
                completeness=score(sums["returned"],sums["planned"]),
                coverage=score(sums["conclusive"],sums["planned"]),
                satisfaction=score(sums["PASS"],sums["conclusive"]),
                reviews=score(sums["tested"],sums["reviews"]),
                trace=score(sums["linked"],sums["planned"]),
                associations=score(sums["associated"],sums["mappings"]),
                evidence=score(sums["evidence"],sums["planned"]),
                relations=group({x["relation"] for x in relations}),
                containment=score(sum(x["ok"] for x in controlled),len(controlled)),
                serialization=group({"MR08","MR09"}), repeat=group({"MR01"}))


def study(defs):
    runs, traces, relations, failures, measured = {}, {}, [], {}, {}
    errors, invalid = [], {}
    for sid,record in defs.items():
        a,src = inputs(record)
        try:
            p,r = pipeline(a,src)
        except Exception as exc:
            failures[sid] = type(exc).__name__
            continue
        counts,paths = describe(p,r)
        actual = dict(cases=len(p.cases),reviews=len(p.threats),mappings=len(p.mappings),
                      results=len(r.results))
        runs[sid] = dict(plan=p.model_dump(), results=semantic(r), counts=counts,
                         contract=True, structure=actual==record["expected"])
        traces[sid] = paths
        measured[sid] = r.model_dump()
        if sid=="S00":
            invalid = negatives(p,r)
            errors = list(containment(p,r))
        relations.extend(relation(i,sid,a,src,p,r) for i in range(1,len(RELATIONS)+1))
    summary = dict(modes=dict(T3=t3.MODE,T4=t4.MODE), failures=failures,
                   metrics=aggregate(runs,relations,errors,failures),negative=invalid,
                   states=dict(Counter(x["state"] for x in relations)),
                   structural=sum(x["structure"] for x in runs.values()))
    return dict(runs=runs,traces=traces,relations=relations,errors=errors,summary=summary), measured


def main():
    now = datetime.now(timezone.utc)
    out = ROOT/now.strftime("run-%Y%m%dT%H%M%S%fZ")
    for folder in ("data","reports","screenshots","manifests"):
        (out/folder).mkdir(parents=True)
    d = out/"data"
    defs = scenarios()
    save(d/"integration_scenarios.json",defs)
    save(d/"definitions.json",dict(seed=SEED,relations=RELATIONS,version="M8.1"))
    frozen = {p.name:sha(p) for p in d.iterdir()}
    study_data,results = study(defs)
    runs, rel, s = study_data["runs"],study_data["relations"],study_data["summary"]
    for name,obj in dict(public_pipeline_results=runs,traceability=study_data["traces"],
                         metamorphic_summary=s["states"],experiment_summary=s,
                         transformations=rel,controlled=study_data["errors"]).items():
        save(d/(name+".json"),obj)
    for name,rows in dict(
        pipeline_summary=[dict(scenario=k,**v["counts"]) for k,v in runs.items()],
        contract_compliance=[dict(scenario=k,contract=v["contract"],structure=v["structure"])
                             for k,v in runs.items()],
        evidence_consistency=[dict(scenario=k,case=c,**row) for k,v in runs.items()
                              for c,row in v["results"].items()],
        metamorphic_relations=rel,error_containment=study_data["errors"],
        serialization_results=[x for x in rel if x["relation"] in ("MR08","MR09")]).items():
        write(d/(name+".csv"),rows)
    stable = {p.name:sha(p) for p in sorted(d.iterdir())}
    save(d/"measured_results.json",results)
    samples,stats = timings()
    write(d/"performance.csv",samples)
    write(d/"performance_summary.csv",stats)
    save(d/"timing.json",dict(samples=samples,stats=stats))
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=T4,text=True).strip()
    sources = {p.relative_to(T4).as_posix():sha(p) for pattern in (
        "integration*/**/*","INTEGRATION.md","adapter.py","validation_demo/report.py",
        "test_adapter.py","test_integration*.py","test_report*.py","test_metamorphic*.py")
        for p in sorted(T4.glob(pattern)) if p.is_file() and "__pycache__" not in p.parts}
    env = dict(python=platform.python_version(),os=platform.system(),arch=platform.machine(),
               packages={n:version(n) for n in ("pydantic","pytest","tree-sitter","tree-sitter-c",
                         "tree-sitter-cpp","rapidfuzz","munkres","networkx","python-can")})
    save(out/"manifests/environment.json",env)
    save(out/"manifests/integration_manifest.json",dict(
        revision=git("rev-parse","HEAD"),branch=git("branch","--show-current"),
        changes=git("status","--porcelain","-uall").splitlines(),source_hashes=sources,
        generated=now.isoformat(),seed=SEED,config="M8.1",definitions=frozen,
        results=s,deterministic=stable,environment=env,browser="pending",
        commands=["python -m t4.integration_research.evaluate",
                  "python -m t4.integration_demo.build RUN","python t4/integration_demo/qa.py RUN"],
        exclusions="Result duration_ms, timings, timestamps, metadata and rendered files",
        limits="Fictional in-memory public T3 and T4 only. No field or T1/T2 validation."))
    inventory(out)
    print(out)


if __name__=="__main__":
    main()
