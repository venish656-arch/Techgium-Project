from collections import Counter


def ratio(n, d):
    return n / d if d else None


def metrics(plan, results):
    rows = results.results
    counts = Counter(x.status for x in rows)
    ids = {x.case_id for x in rows} & {c.id for c in plan.cases}
    n = len(plan.cases)
    conclusive = counts["PASS"] + counts["FAIL"]
    return dict(planned=n, returned=len(rows), conclusive=conclusive,
                completeness=ratio(len(ids), n), coverage=ratio(conclusive, n),
                satisfaction=ratio(counts["PASS"], conclusive),
                **{k: counts[k] for k in ("PASS", "FAIL", "ERROR")})
