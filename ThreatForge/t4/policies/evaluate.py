"""Export deterministic M6 evidence and a separate, variable M5 observation."""
import hashlib
import json
import subprocess
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from ..simulation.scenario import run_happy_path
from ..demo.build import write_csv
from .models import PolicyInputs
from .scenarios import record
from .observations import experiment, SEED

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ROOT = REPO.parent/"ThreatForge-Research-Results"/"M6"


def communication() -> dict:
    """Associate a delivered reading with an independently declared profile afterward."""
    run = run_happy_path((21,))
    if run.status!="complete" or run.closed!=3:
        raise RuntimeError("Ordinary M5 communication incomplete")
    event = next(e for e in run.events if e.category=="DISPLAY_UPDATED")
    return dict(communication=asdict(run), display_event_id=event.event_id,
                policy=record(PolicyInputs(authorized=False)),
                scope="Separate in-memory evaluation after display. No delivery was prevented.")


def save(path: Path, value) -> None:
    """Write portable UTF-8 data with stable newlines."""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf8", newline="\n")


def inventory(out: Path) -> None:
    """Refresh the generated file list after optional rendering."""
    path = out/"manifests/policy_manifest.json"
    meta = json.loads(path.read_bytes())
    meta["files"] = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    save(path,meta)


def evaluate(root: Path = ROOT, command="t4.policies.evaluate") -> tuple[Path,dict]:
    """Run the study and create a unique output directory outside the repository."""
    if root.resolve().is_relative_to(REPO):
        raise ValueError("Choose an external results directory")
    now = datetime.now(timezone.utc)
    out = root/now.strftime("run-%Y%m%dT%H%M%S%fZ")
    out.mkdir(parents=True)
    for folder in ("data","reports","screenshots","manifests"):
        (out/folder).mkdir()
    d = out/"data"
    study = experiment()
    for name,key in [("policy_definitions","definitions"),("policy_observations","states"),
                     ("policy_isolation_summary","isolation"),("policy_repeatability","repeat"),
                     ("named_scenarios","named"),("policy_experiment_summary","summary")]:
        save(d/(name+".json"),study[key])
    for name,key in [("truth_table","truth"),("observations","flat"),
                     ("coverage","coverage"),("isolation","transitions")]:
        write_csv(d/("policy_"+name+".csv"),study[key])
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir())}
    demo = communication()
    save(d/"m5_m6_demonstration.json",demo)
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=REPO,text=True).strip()
    meta = dict(configuration="M6.1",seed=SEED,timestamp_utc=now.isoformat(),
                python=sys.version.split()[0],packages={p:version(p) for p in ("python-can","pydantic","pytest")},
                command="python -m "+command,git_commit=git("rev-parse","HEAD"),
                branch=git("branch","--show-current"),dirty=bool(git("status","--porcelain")),
                named=len(study["named"]),counts=study["summary"],sha256=hashes,
                exclusions="M5 run IDs, communication timing, renderings and manifest are variable.")
    save(out/"manifests/policy_manifest.json",meta)
    s,i,r = study["summary"],study["isolation"],study["repeat"]
    lines = ["# ThreatForge · PID 07300 · Defensive policy observations",
             f"{s['states']} distinct states · {s['observations']} observations · {s['agreements']} reference agreements.",
             "| Policy | Flag | True | False |\n|---|---|---|---|\n"+"\n".join(
                 f"|{p['kind']}|{p['field']}|{p['on']}|{p['off']}|" for p in study["definitions"]),
             f"Isolation: {i['directed']} directed changes, {i['undirected']} unique edges, "
             f"{i['corresponding']} intended changes, {i['unrelated']} unrelated, {i['missing']} missing.",
             f"Repeatability: {r['agreements']}/{r['repetitions']} identical. Seed {SEED} shuffle identical: {r['shuffled_equal']}.",
             "M5 delivered the reading before the permission-off profile was evaluated. No enforcement occurred.",
             "Exhaustive only for this six-Boolean model. No hardware, cryptographic checks or security assurance."]
    (out/"reports/ThreatForge_M6_Policy_Report.md").write_text("\n\n".join(lines),encoding="utf8")
    doc = (HERE/"README.md").read_text(encoding="utf8")
    (out/"README.md").write_text(doc,encoding="utf8")
    (out/"reports/ThreatForge_M6_Judge_Demo_Script.md").write_text(doc[doc.index("## Judge tour"):],encoding="utf8")
    inventory(out)
    study["demo"] = dict(value=demo["communication"]["summary"]["final_value"],
                         kind=demo["policy"]["observations"][0]["kind"],
                         outcome=demo["policy"]["observations"][0]["outcome"],scope=demo["scope"])
    return out,study


if __name__=="__main__":
    print(evaluate()[0])
