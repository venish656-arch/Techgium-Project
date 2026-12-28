"""Shared Results conversion with case-local error handling."""
from time import perf_counter_ns
from shared.models import Plan, Result, Results, check_results
from .observations import acquire, checked, scenario


def compare(expected, actual):
    if expected not in ("REJECT", "LOCKED") or actual not in (
            "ERROR", "ACCEPT", "REJECT", "LOCKED", "UNLOCKED"):
        raise ValueError("Unsupported outcome")
    if actual == "ERROR":
        return "ERROR"
    return "PASS" if actual == expected else "FAIL"


def reason(case, row, status):
    _, inputs, field = scenario(case.kind)
    why = {"PASS": "matches the requirement", "FAIL": "differs from the requirement",
           "ERROR": "is unavailable or invalid. The requirement remains untested"}[status]
    return (f"{case.kind} · {field} = {getattr(inputs, field)}. Expected {case.expected}. "
            f"Observation {row.actual} {why}. "
            f"{'Research substitution' if row.synthetic else row.origin}. Fictional model only.")


def trace(plan):
    """Preserve review-only items and optional mapping provenance."""
    p = Plan.model_validate(plan)
    functions = {f.id: f for f in p.functions}
    mappings = {m.interface_id: m for m in p.mappings}
    links = {}
    for t in p.threats:
        m = mappings[t.interface_id]
        f = functions.get(m.function_id)
        links[t.id] = dict(threat=t.id, interface=t.interface_id, title=t.title,
                           stride=t.stride, mapping=m.status, function=m.function_id,
                           source=f"{f.filename}:{f.line}" if f else None,
                           cases=[c.id for c in p.cases if c.threat_id == t.id])
    return links


def _evaluate(plan, provider):
    p = Plan.model_validate(plan)
    links = trace(p)
    results, details = [], {}
    for case in p.cases:
        start = perf_counter_ns()
        link = links[case.threat_id]
        key, inputs, field = scenario(case.kind)
        row = checked(case, provider)
        status = compare(case.expected, row.actual)
        evidence = reason(case, row, status)
        detail = dict(**link, id=case.id, kind=case.kind, expected=case.expected,
                      scenario=key, field=field, value=getattr(inputs, field),
                      observation=f"{key}:{case.kind}" if row.actual != "ERROR" else None,
                      origin=row.origin, explanation=row.explanation, synthetic=row.synthetic,
                      actual=row.actual, status=status, evidence=evidence)
        ns = perf_counter_ns() - start
        details[case.id] = dict(**detail, ns=ns)
        results.append(Result(case_id=case.id, actual=row.actual, status=status,
                              evidence=evidence, duration_ms=ns // 1_000_000))
    return check_results(p, Results(version=p.version, results=results)), details


def detailed(plan):
    return _evaluate(plan, acquire)


def validate_plan(plan: Plan) -> Results:
    return detailed(plan)[0]
