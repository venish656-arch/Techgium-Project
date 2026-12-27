import csv
import json
from copy import deepcopy

from t3.matcher import match_interfaces
from t3.matcher import MIN_SCORE, SCALE, contributions
from t3.research.baselines import predict
from t3.research.dataset import load
from t3.research.evaluate import experiment, records, write
from t3.research.policy_coverage import evaluate_policy


def test_predeclared_scoring():
    _, _, a, _, fs, _ = load()[0][0]
    i = a.interfaces[0]
    f = next(f for f in fs if f.name == i.name)
    assert contributions(i, f) == dict(name=.4, protocol=.3, data_type=.2, fields=.1)
    assert MIN_SCORE == .5 and SCALE == 10000


def test_name_only_and_duplicate_handling():
    _, _, design, _, functions, _ = load()[0][0]
    f = functions[0]
    i = design.interfaces[0].model_copy(update=dict(name=f.name, fields=[],
                                                    protocol="UNKNOWN", data_type=None))
    j = i.model_copy(update={"id": "ZZ"})
    p = predict([j, i], [f])
    assert [m.function_id for m in p["A1"]] == [f.id, None]
    assert p["A3"][0].status == "unmatched"
    i.name = f.name.upper().replace("_", " ")
    p = predict([i], [f])
    assert p["A1"][0].status == "unmatched"
    assert p["A2"][0].score == 1
    i.name = "zzzzzzzzzz"
    assert predict([i], [f])["A2"][0].function_id is None


def test_same_pool_production_parity_and_order():
    for _, _, a, _, fs, _ in load()[0]:
        before = deepcopy((a, fs))
        p = predict(a.interfaces, fs)
        assert p == predict(a.interfaces[::-1], fs[::-1])
        assert (a, fs) == before
        assert p["A3"] == match_interfaces(a.interfaces, fs, "greedy")
        assert p["A4"] == match_interfaces(a.interfaces, fs)
        for mappings in p.values():
            assert len(mappings) == 5
            used = [m.function_id for m in mappings if m.function_id]
            assert len(used) == len(set(used))
            assert set(used) <= {f.id for f in fs}
            assert all(m.score is None or .5 <= m.score <= 1 for m in mappings)


def test_labels_cannot_change_predictions():
    d, key, a, files, fs, refs = load()[0][0]
    def choices(labels):
        return [(r["algorithm"], r["interface"], r["predicted"], r["score"], r["status"])
                for r in records(d, key, a, files, fs, labels)]
    assert choices(refs) == choices(dict.fromkeys(refs))


def test_policy_expectations():
    rows, summary = evaluate_policy()
    assert summary["examples"] == 14
    assert summary["unsupported"] == summary["restrained"] == 6
    assert summary["missing"] == summary["unexpected"] == 0
    assert summary["valid_risks"] == summary["expected"] == 48
    assert summary["linked"] == 38 and summary["preserved"] == 10
    assert all(r["generated"] == 0 for r in rows if not r["supported"])


def test_full_study_and_serialization(tmp_path):
    tables, report = experiment()
    assert len(tables["scenario_metrics"]) == 24
    assert all(r["N"] == 20 for r in tables["scenario_metrics"])
    assert len(tables["predictions"]) == 480
    assert len({(r["algorithm"], r["architecture"], r["interface"])
                for r in tables["predictions"]}) == 480
    assert len(tables["assignment_comparison"]) == 24
    assert all(r["A4_units"] >= r["A3_units"] for r in tables["assignment_comparison"])
    assert report["adapter_agreements"] == 24
    one = write(tmp_path / "one", tables, report, {})
    two = write(tmp_path / "two", *experiment(), {})
    assert len(list(one.iterdir())) == 9
    for path in one.iterdir():
        assert path.read_bytes() == (two / path.name).read_bytes()
        with path.open(encoding="utf-8-sig", newline="") as stream:
            if path.suffix == ".json":
                assert isinstance(json.load(stream), dict)
            else:
                reader = csv.DictReader(stream)
                assert reader.fieldnames and len(list(reader)) == len(tables[path.stem])
