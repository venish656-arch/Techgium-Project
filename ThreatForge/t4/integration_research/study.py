"""Transformations and controlled observations stay outside both public adapters."""
from collections import Counter
from dataclasses import replace
from random import Random
from unittest.mock import patch
from shared.models import Architecture, Source, Plan, Results, check_plan, check_results
from t3 import adapter as t3
from t4 import adapter as t4
from t4.validation import engine
from t4.validation.metrics import metrics

SEED = 7308
RELATIONS = [
    ("Repeat", "Equivalent semantic results"),
    ("Reverse cases", "Same records by ID"),
    ("Shuffle cases", "Seeded permutation preserves records"),
    ("Retain alternating cases", "Retained IDs preserve records"),
    ("Remove all cases", "No results and undefined coverage"),
    ("Rename IDs", "Inverse rename restores records"),
    ("Duplicate first kind", "One independent new ID"),
    ("Reload Plan JSON", "Equivalent results"),
    ("Reload Results JSON", "Equivalent results"),
    ("Add warning", "No change to readings"),
    ("Reverse sources", "Same Plan and results for distinct filenames"),
    ("Add review only", "No new result"),
    ("Withhold reading", "Only selected ID has ERROR"),
    ("Replace reading", "Only selected ID has FAIL"),
    ("Restore reference", "Native records recovered after substitution")]


def inputs(record):
    return (Architecture.model_validate(record["architecture"]),
            [Source.model_validate(x) for x in record["sources"]])


def pipeline(a, src):
    p = check_plan(a, src, t3.analyze(a, src))
    return p, check_results(p, t4.validate(p))


def semantic(results):
    return {r.case_id: r.model_dump(exclude={"case_id","duration_ms"}) for r in results.results}


def instrument(plan, mode, targets):
    """Temporary test boundary for single-process experiments only."""
    original = engine.acquire

    def fake(case):
        if case.id not in targets:
            return original(case)
        if mode == "exception":
            raise RuntimeError("private-sentinel")
        if mode == "missing":
            return None
        if mode == "malformed":
            return {"actual": False}
        row = original(case)
        if mode == "identity":
            return replace(row, scenario="wrong")
        if mode != "different":
            raise ValueError(mode)
        return replace(row, actual="UNLOCKED" if case.kind=="DEBUG_LOCK" else "ACCEPT",
                       synthetic=True, origin="Test double", explanation="Artificial replacement")

    with patch.object(engine, "acquire", fake):
        return t4.validate(plan)


def relation(i, sid, a, src, plan, native):
    name, expected = RELATIONS[i-1]
    base = semantic(native)
    row = dict(scenario=sid, relation=f"MR{i:02}", name=name, expected=expected,
               before=base, after={}, changed=[], state="NA", reason="")
    need = ("Two cases" if i in (2,3,4) else "One case" if i in (6,7,13,14,15)
            else "Two distinct files" if i==11 else "One review" if i==12 else "Valid Plan")
    row["precondition"] = need
    if (len(base)<2 and need=="Two cases" or not base and need=="One case"
            or i==11 and len({s.filename for s in src})<2 or i==12 and not plan.threats):
        return dict(row, reason=need+" required")
    p = plan.model_copy(deep=True)
    want = base.copy()
    extra = True
    result = None
    try:
        if i==2:
            p.cases.reverse()
        elif i==3:
            Random(SEED).shuffle(p.cases)
            if p.cases==plan.cases:
                p.cases.reverse()
        elif i in (4,5):
            p.cases = p.cases[::2] if i==4 else []
            want = {c.id:base[c.id] for c in p.cases}
        elif i==6:
            want = {}
            for j,c in enumerate(p.cases):
                want[f"Alias{j}"] = base[c.id]
                c.id = f"Alias{j}"
        elif i==7:
            p.cases.append(p.cases[0].model_copy(update={"id":"Additional"}))
            want["Additional"] = base[p.cases[0].id]
        elif i==8:
            p = Plan.model_validate_json(p.model_dump_json())
        elif i==9:
            result = Results.model_validate_json(native.model_dump_json())
            extra = result==native
        elif i==10:
            p.warnings.append("Fictional note")
        elif i==11:
            p,result = pipeline(a,src[::-1])
            extra = p==plan
        elif i==12:
            p.threats.append(p.threats[0].model_copy(update={"id":"ExtraReview"}))
        elif i>=13:
            cid = p.cases[0].id
            test = instrument(p,"exception" if i==13 else "different",{cid})
            if i==15:
                extra = semantic(test)[cid]["status"]=="FAIL"
            else:
                result = test
                item = semantic(test)[cid]
                outcome = "ERROR" if i==13 else "UNLOCKED" if p.cases[0].kind=="DEBUG_LOCK" else "ACCEPT"
                extra = (item["status"]==("ERROR" if i==13 else "FAIL") and item["actual"]==outcome
                         and "private-sentinel" not in item["evidence"] and item["evidence"]!=base[cid]["evidence"])
                want[cid] = item
        if result is None:
            result = t4.validate(p)
        after = semantic(check_results(p,result))
        if i==5:
            extra = metrics(p,result)["coverage"] is None
        changed = sorted(k for k in base.keys()|after.keys() if base.get(k)!=after.get(k))
        ok = after==want and extra
        row.update(after=after, changed=changed, state="PASS" if ok else "FAIL",
                   reason=f"{len(after)} results, {len(changed)} differing IDs. "+
                          ("Relation satisfied" if ok else "Relationship mismatch"))
    except Exception as exc:
        row.update(state="ERROR",reason=type(exc).__name__)
    return row


def negatives(plan, native):
    checks = {}
    for problem in ("duplicate case","missing threat","bad expectation","version","invalid interface",
                    "unknown result","duplicate result","missing result","status","actual","duration","evidence"):
        p,r = plan.model_copy(deep=True), native.model_copy(deep=True)
        x = r.results[0]
        if problem=="duplicate case": p.cases.append(p.cases[0])
        elif problem=="missing threat": p.cases[0].threat_id="Absent"
        elif problem=="bad expectation": p.cases[0].expected="LOCKED"
        elif problem=="version": p.version="0"
        elif problem=="invalid interface": p.threats[0].interface_id="Absent"
        elif problem=="unknown result": x.case_id="Absent"
        elif problem=="duplicate result": r.results[-1]=x
        elif problem=="missing result": r.results.pop()
        elif problem=="status": x.status="FAIL"
        elif problem=="actual": x.actual="UNKNOWN"
        elif problem=="duration": x.duration_ms=-1
        elif problem=="evidence": x.evidence=""
        try:
            if p!=plan:
                t4.validate(p)
            else:
                check_results(plan,r)
        except ValueError:
            checks[problem] = True
        else:
            checks[problem] = False
    return checks


def containment(plan, native):
    base = semantic(native)
    for mode in ("exception","identity","malformed","missing","different","two exceptions"):
        targets = list(base)[:2 if mode=="two exceptions" else 1]
        observed = semantic(instrument(plan,"exception" if mode=="two exceptions" else mode,targets))
        expected = "FAIL" if mode=="different" else "ERROR"
        ok = (set(observed)==set(base) and "private-sentinel" not in str(observed)
              and all(v["status"]==expected if k in targets else v==base[k] for k,v in observed.items()))
        yield dict(mode=mode,targets=targets,expected=expected,ok=ok,records=observed)


def describe(p,r):
    m = metrics(p,r)
    links = engine.trace(p)
    records = semantic(r)
    # Supplement the public record only after checking a separate native acquisition.
    second, details = engine.detailed(p)
    if semantic(second) != records:
        raise ValueError("Supplementary observation differs from public evidence")
    cases = {c.id:c for c in p.cases}
    paths = []
    for t in p.threats:
        link = links[t.id]
        for k in link["cases"] or [None]:
            observation = ({key:details[k][key] for key in
                            ("observation","origin","explanation","scenario","field","value")}
                           if k else None)
            paths.append(dict(**link, id=k, risk=t.risk, supplementary=observation,
                              expected=cases[k].expected if k else None,
                              result=records.get(k)))
    return dict(functions=len(p.functions), mappings=len(p.mappings), reviews=len(p.threats),
                tested=len({c.threat_id for c in p.cases}), associated=sum(bool(x.function_id) for x in p.mappings),
                linked=sum(bool(x["id"] and x["result"]) for x in paths),
                evidence=sum(bool(x.evidence.strip()) for x in r.results), **m), paths
