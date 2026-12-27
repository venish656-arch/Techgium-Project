"""Check raw data independently of summary generation."""
from collections import Counter

import pytest

from t4.policies.observations import experiment, series
from t4.policies.scenarios import states


@pytest.fixture(scope="module")
def study():
    return experiment()


def test_complete_truth_space(study):
    assert set(study["states"]) == {f"S{i:06b}" for i in range(64)}
    for key, state in study["states"].items():
        assert len(state["observations"]) == 6
        for i, row in enumerate(state["observations"]):
            expected = ("UNLOCKED", "LOCKED") if i == 3 else ("REJECT", "ACCEPT")
            assert row["outcome"] == expected[int(key[i+1])]
    assert len(study["flat"]) == study["summary"]["agreements"] == 384
    assert all(study["summary"][k] == 0 for k in ("missing", "inconsistent", "duplicates"))


def test_balanced_counts(study):
    assert Counter(r["outcome"] for r in study["flat"]) == {
        "ACCEPT": 160, "REJECT": 160, "LOCKED": 32, "UNLOCKED": 32}
    counts = Counter((r["kind"], r["state"]) for r in study["flat"])
    assert len(counts) == len(study["truth"]) == len(study["coverage"]) == 12
    assert set(counts.values()) == {32}
    for row in study["coverage"]:
        assert row["total"] == row["agreement"] == 32


def test_every_directed_neighbor(study):
    edges = {(r["start"], r["end"]) for r in study["transitions"]}
    assert len(edges) == len(study["transitions"]) == 384
    assert len({frozenset(e) for e in edges}) == 192
    for a, b in edges:
        assert (b, a) in edges
        assert (int(a[1:], 2) ^ int(b[1:], 2)).bit_count() == 1


def test_only_related_fields_change(study):
    for edge in study["transitions"]:
        a, b = (study["states"][edge[k]] for k in ("start", "end"))
        assert [k for k in a["inputs"] if a["inputs"][k] != b["inputs"][k]] == [edge["field"]]
        assert edge["changed"] == edge["explanations"] == edge["kind"]
        for x, y in zip(a["observations"], b["observations"], strict=True):
            changed = x["condition"] == edge["field"]
            assert edge[x["kind"]] == int(changed)
            for k in ("state", "outcome", "explanation", "reason"):
                assert (x[k] != y[k]) == changed
            assert x["origin"] == y["origin"]


def test_reverse_and_shuffle(study):
    assert series(reversed(states())) == study["states"]
    assert study["repeat"]["shuffled_equal"]
    assert study["repeat"]["agreements"] == study["repeat"]["repetitions"] == 5
    with pytest.raises(ValueError):
        series(states() * 2)
