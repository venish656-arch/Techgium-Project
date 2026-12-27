"""Run the frozen offline study and write a fresh, separate result directory."""
import argparse
import csv
import json
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from t3.adapter import analyze
from t3.matcher import SCALE, MIN_SCORE
from .baselines import METHODS, predict
from .dataset import HASHES, identity, load, require
from .generate import SEED, VERSION
from .metrics import macro, metrics
from .policy_coverage import evaluate_policy

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT.parent.parent / "ThreatForge-Research-Results" / "M4B"


def records(d, name, design, sources, functions, refs):
    results = predict(design.interfaces, functions)
    require(results["A4"] == analyze(design, sources).mappings, "Adapter disagreement")
    names = {i.id: i.name for i in design.interfaces}
    candidates = {f.id: identity(f) for f in functions}
    for method, mappings in results.items():
        require(Counter(m.interface_id for m in mappings) == Counter(names.keys()), name)
        used = set()
        for m in mappings:
            if m.function_id is None:
                require(m.status == "unmatched" and m.score is None, name)
                target = None
            else:
                require(m.function_id in candidates and m.function_id not in used, name)
                used.add(m.function_id)
                require(MIN_SCORE <= m.score <= 1 and
                        m.status == ("review" if m.score < .75 else "matched"), name)
                target = candidates[m.function_id]
            ref = refs[m.interface_id]
            correct = target == ref
            if correct:
                decision = "correct_null" if ref is None else "correct_pair"
            elif target is None:
                decision = "missed"
            else:
                decision = "false_link" if ref is None else "wrong_pair"
            yield dict(scenario=d, architecture=name, interface=m.interface_id,
                       interface_name=names[m.interface_id], algorithm=method,
                       reference=ref, predicted=target, score=m.score, status=m.status,
                       correct=correct, correct_auto=correct and m.status == "matched",
                       reference_unmatched=ref is None, decision=decision)


def compare(rows):
    result = dict(scenario=rows[0]["scenario"], architecture=rows[0]["architecture"])
    picks = {}
    for alg in ("A3", "A4"):
        subset = [r for r in rows if r["algorithm"] == alg]
        picks[alg] = {r["interface"]: r for r in subset}
        result[alg + "_units"] = sum(round((r["score"] or 0)*SCALE) for r in subset)
        for key in ("correct", "TP", "FP", "unmatched", "reviews"):
            result[alg + "_" + key] = metrics(subset)[key]
    require(result["A4_units"] >= result["A3_units"], "Inspect weighted objective")
    differences = []
    for key, r in picks["A3"].items():
        other = picks["A4"][key]
        if r["predicted"] != other["predicted"]:
            differences.append(dict(interface=key, name=r["interface_name"], reference=r["reference"],
                                    greedy=r["predicted"], greedy_score=r["score"],
                                    hungarian=other["predicted"], hungarian_score=other["score"]))
    result["differences"] = json.dumps(differences)
    return result


def experiment():
    pool, summary = load()
    for row in summary:
        print(row, flush=True)
    predictions, comparisons = [], []
    for example in pool:
        batch = list(records(*example))
        predictions.extend(batch)
        comparisons.append(compare(batch))
    keys = {(r["algorithm"], r["architecture"], r["interface"]) for r in predictions}
    require(len(keys) == len(predictions) == 480, "Incomplete prediction grid")
    overall, scenarios, averages = [], [], {}
    for method in METHODS:
        group = [r for r in predictions if r["algorithm"] == method]
        require(len(group) == 120, method)
        overall.append(dict(algorithm=method, **metrics(group)))
        parts = []
        for s in summary:
            d = s["scenario"]
            part = [r for r in group if r["scenario"] == d]
            require(len(part) == 20, d)
            parts.append(dict(scenario=d, algorithm=method, **metrics(part)))
        averages[method] = macro(parts)
        scenarios.extend(parts)
    policy, totals = evaluate_policy()
    wins = {}
    for key in ("units", "correct"):
        deltas = [r["A4_"+key] - r["A3_"+key] for r in comparisons]
        wins[key] = dict(hungarian=sum(x > 0 for x in deltas), equal=deltas.count(0),
                         greedy=sum(x < 0 for x in deltas))
    tables = dict(dataset_summary=summary, predictions=predictions, overall_metrics=overall,
                  scenario_metrics=scenarios, assignment_comparison=comparisons,
                  mismatches=[r for r in predictions if not r["correct"]], policy_coverage=policy)
    report = dict(hashes=HASHES, dataset=summary, overall=overall, scenarios=scenarios,
                  macro=averages, policy=totals, comparison=wins, predictions=len(predictions),
                  adapter_agreements=len(pool), scale=SCALE)
    return tables, report


def manifest():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    packages = ["rapidfuzz", "munkres", "tree-sitter", "tree-sitter-c", "tree-sitter-cpp",
                "pydantic", "pytest"]
    return dict(dataset_version=VERSION, generator_version=VERSION, seed=SEED, sha256=HASHES,
                python=platform.python_version(), packages={p: version(p) for p in packages},
                commit=git("rev-parse", "HEAD"), algorithms=METHODS,
                weights=dict(name=.4, protocol=.3, data_type=.2, fields=.1),
                eligibility=MIN_SCORE, review_below=.75, scenarios=6, architectures=24,
                interfaces=120, command=subprocess.list2cmdline(
                    [sys.executable, "-m", "t3.research.evaluate", *sys.argv[1:]]),
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
                uncommitted_research=bool(git("status", "--porcelain", "--", "t3/research",
                                              "t3/test_research*.py")))


def write(folder, tables, report, environment):
    folder = folder.resolve()
    require(not folder.is_relative_to(ROOT.parent), "Choose a directory outside Git")
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        folder = folder / datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
        folder.mkdir()
    for name, rows in tables.items():
        fields = list((rows or tables["predictions"])[0])
        with (folder / (name+".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    for name, body in [("evaluation_summary", report), ("experiment_manifest", environment)]:
        with (folder / (name+".json")).open("x", encoding="utf8", newline="\n") as stream:
            json.dump(body, stream, indent=2, sort_keys=True, allow_nan=False)
    return folder


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output-dir", type=Path, default=DEFAULT)
    args = cli.parse_args()
    tables, report = experiment()
    print(write(args.output_dir, tables, report, manifest()))
