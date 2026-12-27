"""Pair counts and interface decisions have different denominators."""
from statistics import mean


def ratio(n, d):
    return n / d if d else None


def metrics(rows):
    n = len(rows)
    linked = sum(r["reference"] is not None for r in rows)
    auto = sum(r["status"] == "matched" for r in rows)
    review = sum(r["status"] == "review" for r in rows)
    good = sum(r["correct"] and r["status"] == "matched" for r in rows)
    provisional = sum(r["correct"] and r["status"] == "review" for r in rows)
    tp = good + provisional
    tn = sum(r["correct"] and r["reference"] is None for r in rows)
    fp, fn = auto + review - tp, linked - tp
    return dict(N=n, linked=linked, nulls=n-linked, TP=tp, FP=fp, FN=fn, TN=tn,
                correct=tp+tn, errors=n-tp-tn, automatic=auto, correct_auto=good,
                wrong_auto=auto-good, reviews=review, correct_review=provisional,
                wrong_review=review-provisional, unmatched=n-auto-review,
                accuracy=ratio(tp+tn, n), precision=ratio(tp, tp+fp),
                recall=ratio(tp, linked), f1=ratio(2*tp, 2*tp+fp+fn),
                coverage=ratio(auto, n), review_rate=ratio(review, n),
                unmatched_rate=ratio(n-auto-review, n), null_recall=ratio(tn, n-linked),
                auto_precision=ratio(good, auto), linked_auto_coverage=ratio(good, linked))


def macro(groups):
    """Each defined scenario rate gets equal weight."""
    result = {}
    for key in ("accuracy", "precision", "recall", "f1", "coverage", "review_rate",
                "unmatched_rate", "null_recall", "auto_precision", "linked_auto_coverage"):
        values = [g[key] for g in groups if g[key] is not None]
        result[key] = dict(value=mean(values) if values else None, scenarios=len(values))
    return result
