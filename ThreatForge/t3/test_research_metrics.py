"""Independent decisions for suggested and automatically accepted pairs."""
from t3.research.metrics import macro, metrics


def row(ref, pred, status="matched"):
    return dict(reference=ref, predicted=pred, correct=ref == pred,
                status="unmatched" if pred is None else status)


def test_four_decisions():
    m = metrics([row("F1", "F1"), row("F2", "F4"), row(None, None), row("F3", None)])
    assert [m[k] for k in ("N", "TP", "FP", "FN", "TN", "errors")] == [4, 1, 1, 2, 1, 2]
    assert (m["accuracy"], m["precision"], m["recall"], m["f1"]) == (.5, .5, 1/3, .4)


def test_wrong_pairs_and_false_links():
    m = metrics([row("x", "y"), row(None, "z")])
    assert (m["FP"], m["FN"], m["errors"]) == (2, 1, 2)
    assert m["accuracy"] == m["f1"] == m["null_recall"] == 0


def test_review_vs_auto():
    m = metrics([row("a", "a"), row(None, "b"), row("c", "c", "review"),
                 row("e", "d", "review"), row("f", None)])
    assert m["coverage"] == m["review_rate"] == .4
    assert m["auto_precision"] == .5 and m["linked_auto_coverage"] == .25
    assert m["correct_review"] == m["wrong_review"] == m["wrong_auto"] == 1
    assert m["unmatched_rate"] == .2


def test_no_positives():
    m = metrics([row(None, None)])
    assert m["null_recall"] == m["accuracy"] == 1
    assert all(m[k] is None for k in ("precision", "recall", "f1", "auto_precision"))
    assert metrics([])["accuracy"] is None
    assert metrics([row("a", None)])["f1"] == 0


def test_micro_macro():
    a = [row("a", "a")]
    b = [row("b", None), row("c", None), row(None, "d")]
    assert metrics(a)["f1"] == 1
    assert metrics(a+b)["accuracy"] == .25
    means = macro([metrics(a), metrics(b)])
    assert means["accuracy"] == {"value": .5, "scenarios": 2}
    assert means["null_recall"] == {"value": 0, "scenarios": 1}
