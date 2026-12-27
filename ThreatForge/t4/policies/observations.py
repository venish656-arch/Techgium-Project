"""Independent experimental references. The engine never imports this module."""
from collections import Counter
from dataclasses import asdict, replace
from random import Random
from .engine import evaluate_all
from .scenarios import states, identity, record, NAMED

SEED = 7306
# Explicit truth table written separately from the dispatch and decision code.
# Kind, field, short name, true result, false result, educational purpose.
REFERENCE = (
    ("AUTHORIZATION","authorized","Authorization","ACCEPT","REJECT","Check fictional permission."),
    ("LENGTH","size_within_policy","Length","ACCEPT","REJECT","Read the declared size condition."),
    ("FRESHNESS","fresh","Freshness","ACCEPT","REJECT","Read the fictional freshness label."),
    ("DEBUG_LOCK","debug_locked","Debug lock","LOCKED","UNLOCKED","Describe a local lock flag."),
    ("INTEGRITY","image_approved","Image approval","ACCEPT","REJECT","Read a local approval label."),
    ("INPUT_RANGE","value_in_range","Input range","ACCEPT","REJECT","Read the fictional bounds label."),
)


def isolation() -> tuple[list, dict]:
    """Compare all six records across each directed one-bit transition."""
    rows, pairs = [], set()
    changes = unrelated = missing = inconsistent = 0
    for start in states():
        before = {o.kind:o for o in evaluate_all(start)}
        for kind, field, *_ in REFERENCE:
            end = replace(start, **{field:not getattr(start,field)})
            after = {o.kind:o for o in evaluate_all(end)}
            pairs.add(tuple(sorted((identity(start),identity(end)))))
            changed = [k for k in before if before[k].outcome!=after[k].outcome]
            changed_text = [k for k in before if before[k].explanation!=after[k].explanation]
            changes += kind in changed
            missing += kind not in changed
            unrelated += sum(before[k]!=after[k] for k in before if k!=kind)
            inconsistent += changed_text!=changed
            rows.append(dict(start=identity(start), end=identity(end), field=field,
                             kind=kind, changed="|".join(changed), explanations="|".join(changed_text),
                             **{k:int(k in changed) for k in before}))
    return rows, dict(directed=len(rows), undirected=len(pairs), corresponding=changes,
                      missing=missing, unrelated=unrelated, explanation_differences=inconsistent)


def series(profiles) -> dict:
    """Index observations by state and check the original fields after evaluation."""
    result = {}
    for profile in profiles:
        snapshot = asdict(profile)
        item = record(profile)
        if snapshot!=asdict(profile) or item["id"] in result:
            raise ValueError("Mutation or repeated state")
        result[item["id"]] = item
    return result


def experiment() -> dict:
    """Measure full coverage and repeatability with freshly constructed inputs."""
    records = series(states())
    definitions = [dict(kind=k,field=f,name=n,on=t,off=u,purpose=p) for k,f,n,t,u,p in REFERENCE]
    flat = [dict(**row, **s["inputs"]) for s in records.values() for row in s["observations"]]
    truth, coverage = [], []
    for k,f,_,yes,no,_ in REFERENCE:
        for state,target in [(True,yes),(False,no)]:
            truth.append(dict(kind=k,field=f,state=state,reference=target))
            group = [r for r in flat if r["kind"]==k and r[f] is state]
            counts = Counter(r["outcome"] for r in group)
            agreement = sum(r["condition"]==f and r["state"] is state and r["outcome"]==target
                            and f"{f} = {state} → {target}" in r["explanation"]
                            and r["reason"] in r["explanation"] and r["origin"] in r["explanation"]
                            for r in group)
            coverage.append(dict(kind=k,state=state,total=len(group),agreement=agreement,
                                 **{v:counts[v] for v in ("ACCEPT","REJECT","LOCKED","UNLOCKED")}))
    transitions, iso = isolation()
    repeated = [series(states())==records for _ in range(5)]
    shuffled = states()
    Random(SEED).shuffle(shuffled)
    repeat = dict(repetitions=len(repeated), agreements=sum(repeated), seed=SEED,
                  shuffled_equal=series(shuffled)==records, unchanged_inputs=True)
    summary = dict(policies=len(definitions), states=len(records), observations=len(flat),
                   agreements=sum(r["agreement"] for r in coverage),
                   inconsistent=sum(r["total"]-r["agreement"] for r in coverage),
                   duplicates=len(flat)-len({r["observation_id"] for r in flat}),
                   missing=len(records)*len(definitions)-len(flat),
                   outcomes=dict(Counter(r["outcome"] for r in flat)))
    return dict(definitions=definitions,states=records,named=[records[k] for k,_ in NAMED],
                flat=flat,truth=truth,coverage=coverage,transitions=transitions,
                isolation=iso,repeat=repeat,summary=summary)
