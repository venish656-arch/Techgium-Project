"""Prespecified ternary profiles. Digits follow the computed Plan order."""
from collections import Counter
from itertools import product
from random import Random
from statistics import median
from time import perf_counter_ns
from shared.models import Architecture, Plan, check_results
from shared.samples import sample, sources
from t3.adapter import analyze
from ..validation.engine import _evaluate, detailed, compare, reason, validate_plan
from ..validation.observations import acquire, Reading
from ..validation.metrics import metrics, ratio

SEED = 7307
LABELS = ("PASS", "FAIL", "ERROR")
REFERENCE = {
    "REJECT": (("REJECT", "PASS"), ("ACCEPT", "FAIL"), ("ERROR", "ERROR")),
    "LOCKED": (("LOCKED", "PASS"), ("UNLOCKED", "FAIL"), ("ERROR", "ERROR")),
}


def native_plan():
    return analyze(sample(Architecture), sources())


def controlled(plan, code):
    if len(code) != len(plan.cases) or set(code) - set("012"):
        raise ValueError("Invalid profile")
    choices = dict(zip((c.id for c in plan.cases), code, strict=True))

    def provider(case):
        base = acquire(case)
        digit = choices[case.id]
        if digit == "0":
            return base
        if digit == "2":
            raise LookupError("Deliberate absence")
        alt = "UNLOCKED" if case.kind == "DEBUG_LOCK" else "ACCEPT"
        return Reading(base.scenario, case.kind, alt, "Synthetic replacement",
                       f"Research only. Replaced native {base.actual} with {alt}.", True)
    results, details = _evaluate(plan, provider)
    for cid, digit in choices.items():
        if digit == "2":
            details[cid].update(synthetic=True, origin="Synthetic absence",
                                explanation="Research profile withheld the observation. No valid reading.")
        elif digit == "1":
            details[cid]["observation"] = "replacement:" + cid
    return results, details


def stable(details):
    return {k: {a: b for a, b in row.items() if a != "ns"} for k, row in details.items()}


def sweep(plan, shuffle=False):
    codes = ["".join(p) for p in product("012", repeat=len(plan.cases))]
    if shuffle:
        Random(SEED).shuffle(codes)
    return {code: stable(controlled(plan, code)[1]) for code in codes}


def isolation(records, ids):
    matrix = [[0 for _ in ids] for _ in ids]
    pairs = set()
    total = missing = unrelated = unstable = unchanged = correct = 0
    for code, before in records.items():
        for i, key in enumerate(ids):
            for digit in "012":
                if digit == code[i]:
                    continue
                other = code[:i] + digit + code[i+1:]
                pairs.add(tuple(sorted((code, other))))
                after = records[other]
                total += 1
                changes, evidence = [], []
                for j, cid in enumerate(ids):
                    if before[cid]["status"] != after[cid]["status"]:
                        matrix[i][j] += 1
                        changes.append(cid)
                    if before[cid] != after[cid]:
                        evidence.append(cid)
                missing += key not in changes
                unrelated += len(set(changes) - {key})
                unstable += len(set(evidence) - {key})
                unchanged += key not in evidence
                correct += changes == evidence == [key]
    return dict(matrix=matrix, directed=total, unique=len(pairs), correct=correct,
                missing=missing, unrelated=unrelated, unstable=unstable, unchanged=unchanged,
                agreement=ratio(correct, total))


def summarize(plan, records):
    ids = [c.id for c in plan.cases]
    cm = [[0]*3 for _ in LABELS]
    issues, rows, summaries = [], [], []
    exact = missing = duplicates = 0
    for code, details in records.items():
        counts = Counter()
        previous = len(issues)
        missing += len(set(ids) - details.keys())
        duplicates += len(details) - len({r["id"] for r in details.values()})
        for c, digit in zip(plan.cases, code, strict=True):
            row = details[c.id]
            actual, ref = REFERENCE[c.expected][int(digit)]
            status = row["status"]
            cm[LABELS.index(ref)][LABELS.index(status)] += 1
            counts[status] += 1
            item = dict(profile="P"+code, reference=ref, **row)
            rows.append(item)
            if (row["actual"], status, row["id"]) != (actual, ref, c.id):
                issues.append(item)
        exact += previous == len(issues)
        summaries.append(dict(profile="P"+code, **{k: counts[k] for k in LABELS}))
    correct = sum(cm[i][i] for i in range(3))
    unexpected = {k: sum(row[i] for j, row in enumerate(cm) if i != j)
                  for i, k in enumerate(LABELS)}
    result = dict(profiles=len(records), classifications=len(rows), exact=exact,
                  agreement=correct, confusion=cm, unexpected=unexpected,
                  recognition={k: ratio(cm[i][i], sum(cm[i])) for i,k in enumerate(LABELS)},
                  unexpected_success=ratio(unexpected["PASS"], sum(map(sum, cm[1:]))),
                  missing=missing, duplicates=duplicates, contract_valid=len(records),
                  isolation=isolation(records, ids), discrepancies=issues)
    return result, rows, summaries


def subset(plan, cases):
    return Plan.model_validate(plan.model_copy(update={"cases": cases}))


def structural(plan):
    cases = plan.cases
    shuffled = cases.copy()
    Random(SEED).shuffle(shuffled)
    repeated = cases[0].model_copy(update={"id": "Extra"})
    checks = {}
    for name, group in dict(empty=[], single=cases[:1], partial=cases[1:4],
                            reversed=cases[::-1], shuffled=shuffled,
                            repeated=cases+[repeated]).items():
        results = validate_plan(subset(plan, group))
        checks[name] = [x.case_id for x in results.results] == [c.id for c in group]
    for name, bad in [("invalid", lambda c: None), ("exception", lambda c: 1/0)]:
        results, _ = _evaluate(plan, lambda c: bad(c) if c.id == cases[0].id else acquire(c))
        checks[name] = [r.status for r in results.results] == ["ERROR"]+["PASS"]*(len(cases)-1)
    valid = validate_plan(plan)
    for name, bad in [("duplicate", valid.results[:1]*2+valid.results[2:]),
                      ("missing", valid.results[1:])]:
        try:
            check_results(plan, valid.model_copy(update={"results": bad}))
        except ValueError:
            checks[name] = True
        else:
            checks[name] = False
    return checks


def performance(plan):
    samples, stats = [], []
    for n in (1, 6, 12, 24, 50, 100):
        cases = [plan.cases[i % len(plan.cases)].model_copy(update={"id": f"B{i}"})
                 for i in range(n)]
        p = subset(plan, cases)
        readings = [(c, acquire(c)) for c in cases]
        evidence = [(c, r, compare(c.expected, r.actual)) for c, r in readings]
        tasks = dict(acquire=lambda: [acquire(c) for c in cases],
                     compare=lambda: [compare(c.expected,r.actual) for c,r in readings],
                     evidence=lambda: [reason(*args) for args in evidence],
                     complete=lambda: validate_plan(p))
        for stage, task in tasks.items():
            for _ in range(3):
                task()
            times = []
            for i in range(30):
                start = perf_counter_ns()
                task()
                ns = perf_counter_ns()-start
                samples.append(dict(size=n, stage=stage, trial=i+1, ns=ns))
                times.append(ns/1e6)
            stats.append(dict(size=n, stage=stage, median=median(times),
                              p95=sorted(times)[28], minimum=min(times), maximum=max(times)))
    return samples, stats
