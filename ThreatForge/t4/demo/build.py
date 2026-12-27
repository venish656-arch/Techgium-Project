"""Run the measurements before rendering anything. Never overwrite a previous run."""
import argparse
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

import can
from ..simulation.scenario import DEFAULT, run_happy_path
from ..simulation.evidence import aggregate
from ..simulation.transport import TIMEOUT

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROOT = REPO.parent/"ThreatForge-Research-Results"/"M5"


def experiment(quick=False):
    workloads = (5,) if quick else (1,5,20,50)
    scenarios = {}
    for size in workloads:
        values = tuple(DEFAULT[i % len(DEFAULT)] for i in range(size))
        scenarios[str(size)] = run_happy_path(values)
    repeats = [run_happy_path() for _ in range(5 if quick else 100)]
    return scenarios, repeats


def row(run):
    return dict(run_id=run.run_id, channel=run.channel, status=run.status,
                opened=run.opened, closed=run.closed, inputs=list(run.inputs),
                observed=[asdict(x) for x in run.history], **asdict(run.summary))


def write_csv(path, rows):
    def cell(value):
        if isinstance(value,(list,tuple)):
            return json.dumps(value)
        if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
            return "'"+value
        return value
    with path.open("x",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        for record in rows:
            writer.writerow({k:cell(v) for k,v in record.items()})


def html(payload):
    def template(name):
        return (HERE/"templates"/name).read_text(encoding="utf8")
    encoded = json.dumps(payload,allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    return (template("index.html").replace("__CSS__",template("styles.css"))
            .replace("__JS__",template("app.js")).replace("__RUNS__",encoded))


def report(scenarios,summary):
    lines = ["# ThreatForge • M5 virtual communication", "",
             "Fictional comfort points. One isolated process-local broadcast channel per run.",
             "", "|Requested|Completed|Gateway in / out|Display in / updates|Timeouts|Errors|Elapsed ms|",
             "|---|---|---|---|---|---|---|"]
    for r in scenarios.values():
        s = r.summary
        lines.append(f"|{s.requested}|{s.completed}|{s.received_gateway} / {s.forwarded}|"
                     f"{s.received_display} / {s.updates}|{s.timeouts}|{s.errors}|{s.elapsed_ns/1e6:.6f}|")
    lines += ["","## Independent five-reading runs","",
              f"{summary['complete']}/{summary['runs']} complete. "
              f"{summary['completed']}/{summary['requested']} readings observed and verified.",
              "", *[f"- {k.replace('_',' ')} • {v}" for k,v in summary.items()],
              "", "Timing includes endpoint setup and shutdown. Playback pacing is independent.",
              "All measurements are local. No hardware, security, safety or universal reliability inference."]
    return "\n".join(lines)


def build(root=ROOT, quick=False):
    root = Path(root).resolve()
    if root.is_relative_to(REPO):
        raise ValueError("Outputs must stay outside Git")
    now = datetime.now(timezone.utc)
    out = root/now.strftime("run-%Y%m%dT%H%M%S%fZ")
    out.mkdir(parents=True)
    for name in ("data","reports","screenshots","manifests"):
        (out/name).mkdir()
    scenarios,repeats = experiment(quick)
    runs = list(scenarios.values())+repeats
    metrics = aggregate(repeats)
    payload = dict(scenarios={k:asdict(v) for k,v in scenarios.items()},
                   reliability=metrics, durations_ms=[r.summary.elapsed_ns/1e6 for r in repeats])
    events = [asdict(e) for r in runs for e in r.events]
    summaries = [row(r) for r in scenarios.values()]
    def save(path,obj):
        (out/path).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding="utf8")
    for name,records in (("simulation_events",events),("simulation_summary",summaries)):
        save("data/"+name+".json",records)
        write_csv(out/"data"/(name+".csv"),records)
    write_csv(out/"data/reliability_runs.csv",[row(r) for r in repeats])
    save("data/reliability_summary.json",metrics)
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=REPO,text=True).strip()
    manifest = dict(version="M5.1",python=sys.version.split()[0],python_can=can.__version__,
                    backend="can.interfaces.virtual.VirtualBus",scenario="Synthetic comfort relay",
                    timing="perf_counter_ns; relative ns and run durations in ms",unit="comfort points",
                    timeout_seconds_per_operation=TIMEOUT,receive_attempts=2,
                    git_commit=git("rev-parse","HEAD"),branch=git("branch","--show-current"),
                    dirty=bool(git("status","--porcelain")),timestamp_utc=now.isoformat(),
                    command="python -m t4.demo.build "+("--quick" if quick else "--full"),
                    demonstration_runs={k:v.run_id for k,v in scenarios.items()},
                    default_inputs=DEFAULT,independent_runs=len(repeats),all_runs=aggregate(runs))
    save("manifests/simulation_manifest.json",manifest)
    (out/"ThreatForge_Virtual_ECU_Monitor.html").write_text(html(payload),encoding="utf8")
    (out/"reports/ThreatForge_M5_Simulation_Report.md").write_text(report(scenarios,metrics),encoding="utf8")
    doc = (HERE.parent/"simulation/README.md").read_text(encoding="utf8")
    (out/"README.md").write_text(doc,encoding="utf8")
    (out/"reports/ThreatForge_M5_Judge_Demo_Script.md").write_text(doc[doc.index("## Judge tour"):],encoding="utf8")
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick",action="store_true")
    mode.add_argument("--full",action="store_true")
    print(build(quick=parser.parse_args().quick))
