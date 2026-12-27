"""Compute assignments without references, then join annotations by identity."""

from ..baselines import predict
from ..dataset import identity, require
from ..experiments.scoring import solve, WEIGHTS, available
from ..metrics import metrics
from .dataset import load, read

METHODS = ("B1", "B2", "B3", "H0", "H1", "H2", "H3")


def predictions(a, fs):
    names = {f.id: identity(f) for f in fs}
    predict_once = predict(a.interfaces, fs)
    out = {}
    for method, key in zip(METHODS, ("A1", "A2", "A3", "A4")):
        out[method] = [dict(interface=m.interface_id, predicted=names.get(m.function_id),
                            score=m.score, status=m.status) for m in predict_once[key]]
    for method, opts in zip(METHODS[4:], (dict(strategy="M1"), dict(strategy="M2"),
                                           dict(weights=WEIGHTS[1]))):
        out[method] = [{k: r[k] for k in ("interface","predicted","score","status")}
                       for r in solve(a.interfaces, fs, **opts)]
    return out


def summarize(rows):
    return dict(**metrics(rows), missed=sum(r["status"]=="unmatched" and r["reference"] is not None
                                           for r in rows))


def evaluate():
    pool = load()
    rows, blind = [], []
    for domain, key, a, _, fs, truth in pool:
        decisions = predictions(a, fs)
        for i in a.interfaces:
            for f in fs:
                blind.append(dict(architecture=key, interface=i.id,
                                  design=i.model_dump_json(), candidate=identity(f),
                                  metadata=f.model_dump_json()))
        missing = {i.id for i in a.interfaces if not all(available(i))}
        for method, group in decisions.items():
            require({r["interface"] for r in group} == set(truth) and len(group)==5, method)
            for r in group:
                ref = truth[r["interface"]]
                rows.append(dict(architecture=key, domain=domain, method=method, **r,
                                 reference=ref, correct=r["predicted"]==ref,
                                 incomplete=r["interface"] in missing))
    def group(method, key=None):
        return [r for r in rows if r["method"]==method and (not key or r["architecture"]==key)]
    return dict(heldout_predictions=rows,
                heldout_errors=[r for r in rows if not r["correct"]],
                heldout_metrics=[dict(method=m, **summarize(group(m))) for m in METHODS],
                heldout_missing=[dict(method=m, **summarize([r for r in group(m) if r["incomplete"]]))
                                 for m in METHODS],
                heldout_by_architecture=[dict(architecture=k, method=m, **summarize(group(m,k)))
                                         for _,k,*_ in pool for m in METHODS],
                reviewer_inputs=blind, reference_review_sheet=read("heldout_references"))
