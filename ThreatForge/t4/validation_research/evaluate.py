"""Generate a new external experiment. No previous output is read."""
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from ..demo.build import write_csv
from ..validation.engine import detailed, trace
from ..validation.metrics import metrics
from .experiments import (native_plan, sweep, summarize, performance, structural,
                          stable, LABELS, SEED, REFERENCE)

T4 = Path(__file__).resolve().parents[1]
ROOT = T4.parents[2]/"ThreatForge-Research-Results"/"M7"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf8", newline="\n")


def inventory(out):
    path = out/"manifests/validation_manifest.json"
    meta = json.loads(path.read_bytes())
    meta["files"] = {p.relative_to(out).as_posix(): digest(p) for p in sorted(out.rglob("*"))
                     if p.is_file() and p != path}
    save(path, meta)


def compact(plan, records):
    bank, profiles = [], {}
    for code, details in records.items():
        indices = []
        if set(details) != {c.id for c in plan.cases}:
            raise ValueError("Invalid profile keys")
        for case in plan.cases:
            row = details[case.id]
            if row["id"] != case.id or row["expected"] != case.expected:
                raise ValueError("Invalid evidence link")
            if row not in bank:
                bank.append(row)
            indices.append(bank.index(row))
        profiles[code] = indices
    return dict(bank=bank, profiles=profiles)


def evaluate():
    now = datetime.now(timezone.utc)
    out = ROOT/now.strftime("run-%Y%m%dT%H%M%S%fZ")
    data = out/"data"
    for name in ("data", "manifests", "reports", "screenshots"):
        (out/name).mkdir(parents=True)
    p = native_plan()
    ids = [c.id for c in p.cases]
    native, details = detailed(p)
    records = sweep(p)
    s, rows, summaries = summarize(p, records)
    repeat = dict(trials=[sweep(p) == records for _ in range(5)],
                  shuffle=sweep(p, True) == records, seed=SEED)
    restored = stable(detailed(p)[1])
    links = trace(p)
    s.update(native=metrics(p, native), structural=structural(p), repeat=repeat,
             traceable=sum(c.id in links[c.threat_id]["cases"] for c in p.cases),
             mapped=sum(bool(links[c.threat_id]["function"]) for c in p.cases),
             restored=restored == stable(details), ids=ids, labels=LABELS)
    corrections = []
    for code, profile in records.items():
        for k, row in profile.items():
            after = restored[k]
            corrections.append(dict(profile="P"+code, case=k, expected=row["expected"],
                                    before=row["actual"], previous=row["status"],
                                    after=after["actual"], restored=after["status"],
                                    changed=row["status"] != after["status"],
                                    evidence=after["evidence"]))
    for name, obj in dict(native_normalized=stable(details), traceability=links,
                          repeatability=repeat, isolation_summary=s["isolation"],
                          experiment_summary=s, restored=restored,
                          profiles=compact(p, records), plan=p.model_dump()).items():
        save(data/(name+".json"), obj)
    for name, table in dict(synthetic_profiles=[dict(profile="P"+k, **dict(zip(ids,k)))
                                                for k in records],
                            verdict_classifications=rows, scenario_summary=summaries,
                            correction_comparison=corrections).items():
        write_csv(data/(name+".csv"), table)
    for name, keys, matrix in [("confusion", LABELS, s["confusion"]),
                               ("isolation", ids, s["isolation"]["matrix"])]:
        write_csv(data/(name+"_matrix.csv"), [dict(row=k, **dict(zip(keys, values)))
                                              for k, values in zip(keys, matrix)])
    deterministic = {f.name: digest(f) for f in sorted(data.iterdir())}
    save(data/"native_validation_results.json", native.model_dump())
    save(data/"native_validation_evidence.json", details)
    samples, stats = performance(p)
    write_csv(data/"performance.csv", samples)
    save(data/"timing.json", stats)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=T4, text=True).strip()

    sources = {f.relative_to(T4).as_posix(): digest(f)
               for pattern in ("validation*/**/*", "test_validation*.py")
               for f in sorted(T4.glob(pattern)) if f.is_file() and "__pycache__" not in f.parts}
    save(out/"manifests/environment.json", dict(python=platform.python_version(),
         system=platform.system(), packages={n: version(n) for n in ("pydantic","pytest","python-can")}))
    save(out/"manifests/validation_manifest.json",
         dict(timestamp=now.isoformat(), revision=git("rev-parse","HEAD"),
              branch=git("branch","--show-current"), changes=git("status","--porcelain","-uall").splitlines(),
              configuration="M7.1", seed=SEED, reference=REFERENCE, counts=s,
              source_hashes=sources, deterministic=deterministic, browser="pending",
              limits="Synthetic finite domain. No physical verification.",
              exclusions="Per-case ns and ms, benchmarks, environment, timestamps and rendered materials.",
              commands=["python -m t4.validation_research.evaluate",
                        "python -m t4.validation_demo.build RUN","python t4/validation_demo/qa.py RUN"]))
    inventory(out)
    return out


if __name__ == "__main__":
    print(evaluate())
