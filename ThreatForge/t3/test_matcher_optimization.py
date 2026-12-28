"""Regression checks for execution-local matcher preprocessing."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from unittest.mock import patch

import pytest

from shared.models import Architecture, Results, check_plan, check_results
from shared.samples import sample, sources
from t3 import adapter, matcher
from t3.parser import parse_sources
from t4.adapter import validate


def demo():
    return sample(Architecture).interfaces, parse_sources(sources())


def repeated(rows, columns):
    interfaces, functions = demo()
    return (
        [interfaces[0].model_copy(update={"id": f"I{j}"}) for j in range(rows)],
        [functions[0].model_copy(update={"id": f"F{j}", "filename": f"unit{j}.c"})
         for j in range(columns)],
    )


@pytest.mark.parametrize("method", ["hungarian", "greedy", "exact"])
def test_normalization_scales_with_inputs(method):
    interfaces, functions = repeated(8, 11)
    with patch.object(matcher, "normalize_name", wraps=matcher.normalize_name) as normalize:
        matcher.match_interfaces(interfaces, functions, method)
    # One name and one field per record, including the exact-name gate.
    assert normalize.call_count == 2 * (8 + 11)


def test_matrix_matches_individual_explanations_without_mutation():
    interfaces, functions = demo()
    interfaces[0].name = "CANSpeed"
    interfaces[0].fields = ["Speed", "speed", "___", "sampleTime"]
    functions[0].fields = ["speed", "sample_time", "other"]
    interfaces[1].protocol = "UNKNOWN"
    interfaces[1].data_type = None
    interfaces[1].fields = []
    i, f = interfaces[0], functions[0]
    assert matcher.features(i, f) == dict(name=1, protocol=1, data_type=1, fields=2/3)
    assert matcher.contributions(i, f) == dict(name=.4, protocol=.3, data_type=.2, fields=(2/3)*.1)
    inputs = interfaces[::-1], functions[::-1]
    original = deepcopy(inputs)
    matrix = matcher.similarity_matrix(*inputs)
    assert matrix == {i.id: {f.id: round(sum(matcher.contributions(i, f).values()), 4)
                             for f in functions} for i in interfaces}
    assert matrix["I1"]["F1"] == .9667
    assert matrix["I2"]["F2"] == .4
    assert list(matrix) == ["I1", "I2"]
    assert list(matrix["I1"]) == ["F1", "F2"]
    matcher.match_interfaces(*inputs)
    assert inputs == original


@pytest.mark.parametrize("protocol,fields,score,status", [
    ("UNKNOWN", [], None, "unmatched"),
    ("UNKNOWN", ["speed"], .50, "review"),
    ("CAN", ["speed", "other"], .75, "matched"),
])
def test_thresholds_after_preparation(protocol, fields, score, status):
    interfaces, functions = demo()
    i = interfaces[0].model_copy(update=dict(protocol=protocol, data_type=None, fields=fields))
    result, = matcher.match_interfaces([i], functions[:1])
    assert (result.function_id, result.score, result.status) == (
        "F1" if score is not None else None, score, status)


@pytest.mark.parametrize("method", ["hungarian", "greedy", "exact"])
def test_ties_across_files_keep_distinct_ids(method):
    rows, cols = repeated(3, 2)
    result = matcher.match_interfaces(rows, cols, method)
    assert result == matcher.match_interfaces(rows[::-1], cols[::-1], method)
    assert {x.function_id for x in result} == {"F0", "F1", None}
    assert [x.score for x in result if x.function_id] == [1., 1.]


def test_exact_gate_rejects_empty_normalized_names():
    rows, cols = repeated(1, 1)
    rows[0].name = "___"
    cols[0].name = "---"
    assert matcher.match_interfaces(rows, cols)[0].score == .6
    assert matcher.match_interfaces(rows, cols, "exact")[0].function_id is None


def test_empty_axes_and_duplicate_id_recovery():
    rows, cols = demo()
    assert matcher.similarity_matrix([], cols) == {}
    assert matcher.similarity_matrix(rows, []) == {"I1": {}, "I2": {}}
    with pytest.raises(ValueError, match="Duplicate ID"):
        matcher.match_interfaces([], cols * 2)
    with pytest.raises(ValueError, match="Duplicate ID"):
        matcher.match_interfaces(rows * 2, [])
    with pytest.raises(ValueError, match="Unknown method"):
        matcher.match_interfaces(rows, cols, "invalid")
    assert [r.score for r in matcher.match_interfaces(rows, cols)] == [1., 1.]


def test_reused_ids_and_mutated_metadata_do_not_reuse_previous_values():
    rows, cols = repeated(1, 1)
    assert matcher.match_interfaces(rows, cols)[0].score == 1.
    rows[0].name = "zzz"
    assert matcher.match_interfaces(rows, cols)[0].score == .6
    rows[0].name = "canSpeed"
    cols[0].fields = []
    assert matcher.match_interfaces(rows, cols)[0].score == .9
    cols[0].protocol = "UNKNOWN"
    assert matcher.match_interfaces(rows, cols)[0].score == .6


def test_independent_requests_match_sequential_results():
    renamed = repeated(1, 1)
    renamed[0][0].name = "Other"
    sparse = repeated(1, 1)
    sparse[0][0].protocol = "UNKNOWN"
    sparse[0][0].fields = []
    sparse[0][0].data_type = None
    requests = [demo(), repeated(12, 15), renamed, ([], []), sparse, repeated(1, 1)]
    original = deepcopy(requests)

    def run(request):
        return matcher.match_interfaces(*request)

    expected = list(map(run, requests))
    assert expected[-1] != expected[-2] != expected[2]
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(run, requests * 8)) == expected * 8
    assert list(map(run, requests)) == expected
    assert requests == original


def test_public_handover_after_matching():
    architecture, files = sample(Architecture), sources()
    plan = check_plan(architecture, files, adapter.analyze(architecture, files))
    results = check_results(plan, validate(plan))
    assert check_results(plan, Results.model_validate_json(results.model_dump_json())) == results
    assert {r.case_id for r in results.results} == {c.id for c in plan.cases}
    assert len(results.results) == 6
