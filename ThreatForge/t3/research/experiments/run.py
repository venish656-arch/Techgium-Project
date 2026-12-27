"""M4C numerical entry point. Run in the project environment."""
import argparse
import csv
import json
import os
import platform
import sys
from datetime import datetime,timezone
from pathlib import Path
from statistics import mean

from ..dataset import load, require
from ..evaluate import experiment, manifest, DEFAULT
from .study import numerical, ELIG, AUTO
from .scoring import ABLATIONS, WEIGHTS
from .performance import benchmark, BUDGET


def hardware():
    info = dict(os=platform.platform(),python=platform.python_version(),
                logical_processors=os.cpu_count(),cpu=platform.processor())
    if sys.platform=="win32":
        import ctypes
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            info["cpu"] = winreg.QueryValueEx(key,"ProcessorNameString")[0].strip()
        memory = ctypes.c_ulonglong()
        if ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(memory)):
            info["installed_GiB"] = memory.value / 1048576
    return info


def save(path,obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding="utf8")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--seed",type=int,default=7300)
    cli.add_argument("--output-dir",type=Path,default=DEFAULT.parent/"M4C")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--quick",action="store_true")
    mode.add_argument("--full",action="store_true")
    args = cli.parse_args()
    start = datetime.now(timezone.utc)
    root = args.output_dir.resolve()/start.strftime("run-%Y%m%dT%H%M%S%fZ")
    require(not root.is_relative_to(Path(__file__).resolve().parents[4]),"Outside Git only")
    root.mkdir(parents=True)
    print(root,flush=True)
    for name in ("data","reports","charts","manifests"):
        (root/name).mkdir()
    tables,report = experiment()
    pool,summary = load()
    require([r["correct"] for r in tables["overall_metrics"]]==[30,91,97,102]
            and sum(r["candidates"] for r in summary)==139 and report["predictions"]==480,
            "M4B reproduction failed")
    data = numerical(pool,tables,args.seed)
    print("24/24 production parity",flush=True)
    tables.update(data)
    env = hardware()
    save(root/"manifests/environment.json",env)
    meta = manifest()
    meta.update(command="python -m t3.research.experiments.run "+" ".join(
        x for x in sys.argv[1:] if not ("/" in x or chr(92) in x)),
        experiment_version="1.0",hardware=env,started=start.isoformat(),
        experiment_seed=args.seed,mask_seeds=list(range(args.seed,args.seed+5)),
        masks="D1/D2/D6 nested shuffled protocol/type/field slots, see metadata_masks.csv",
        weight_grid=WEIGHTS,ablations=ABLATIONS,eligibility_grid=ELIG,automatic_grid=AUTO,
        budget_seconds=BUDGET,warmups=2,timing="perf_counter_ns to ms, pilot included in warmups",
        working_tree=__import__("subprocess").check_output(
            ["git","status","--short","--branch","-uall"],text=True).splitlines())
    meta["uncommitted_research"] = len(meta["working_tree"])>1
    tables.update(benchmark(args.seed,args.quick))
    for name,rows in tables.items():
        with (root/"data"/(name+".csv")).open("x",newline="",encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream,fieldnames=list(rows[0]) if rows else
                ["interfaces","candidates","iteration","phase"])
            writer.writeheader()
            writer.writerows(rows)
    for k in ("architecture_stability","scenario_stability"):
        gaps = [r["omitted_gap_pp"] for r in tables[k]]
        report[k] = dict(minimum=min(gaps),maximum=max(gaps),mean=mean(gaps))
    report.update({k:tables[k] for k in ("ablation_results","weight_sensitivity",
        "missing_metadata_results","automatic_threshold_results","eligibility_threshold_results",
        "error_breakdown","scalability_summary")})
    report["production_parity"] = len(pool)
    meta["timings"] = tables["scalability_summary"]
    save(root/"manifests/experiment_summary.json",report)
    meta["files"] = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())
    save(root/"manifests/experiment_manifest.json",meta)


if __name__=="__main__":
    main()
