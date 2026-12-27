from collections import Counter
from unittest.mock import patch

import pytest
from shared.models import Architecture, Source
from t3.research.dataset import identity, load, read, validate
from t3.research.generate import build, policies


def test_frozen_data_and_provenance():
    with patch("t3.matcher.assign", side_effect=AssertionError):
        assert build() == (read("mapping_benchmark"), read("mapping_ground_truth"))
        assert policies() == read("policy_benchmark")
        pool, summary = load()
    assert len({p[1] for p in pool}) == len(pool) == 24
    assert Counter(p[0] for p in pool) == {f"D{j}": 4 for j in range(1, 7)}
    assert sum(s["linked"] for s in summary) == 110
    assert sum(s["unmatched"] for s in summary) == 10
    for d, name, design, files, functions, refs in pool:
        assert isinstance(design, Architecture) and all(isinstance(s, Source) for s in files)
        assert len(refs) == len(design.interfaces) == 5
        assert set(refs) == {i.id for i in design.interfaces}
        linked = [v for v in refs.values() if v is not None]
        assert len(set(linked)) == len(linked)
        assert set(linked) <= {identity(f) for f in functions}
        assert (len(linked) < 5) == (d == "D6")
        assert not design.warnings


@pytest.mark.parametrize("fault", ["missing", "duplicate", "reuse", "absent", "leak", "parse"])
def test_reject_invalid_benchmark(fault):
    data, labels = build()
    if fault == "missing":
        labels.pop()
    elif fault == "duplicate":
        labels.append(labels[0])
    elif fault == "reuse":
        labels[0]["target"] = labels[1]["target"]
    elif fault == "absent":
        labels[0]["target"] = "missing.c:unknown"
    elif fault == "leak":
        data[0]["design"]["interfaces"][0]["target"] = labels[0]["target"]
    else:
        data[0]["sources"][0]["text"] = "void broken("
    with pytest.raises(ValueError):
        validate(data, labels)
