"""Synthetic comparisons and independent small-matrix optimality checks."""

from itertools import product

import pytest

from shared.models import Architecture, Mapping
from shared.samples import sample, sources
from t3.matcher import (
    assign, contributions, cost_matrix, field_similarity, known_equal,
    match_interfaces, name_similarity, normalize_name, similarity_matrix,
)
from t3.parser import parse_sources


def demo():
    return sample(Architecture).interfaces, parse_sources(sources())


def total(mappings):
    return sum(m.score or 0 for m in mappings)


@pytest.mark.parametrize("name", [
    "can_speed", "CAN Speed", "canSpeed", "CanSpeed", "CANSpeed", "  CAN-- /  Speed ",
])
def test_normalize(name):
    assert normalize_name(name) == "can speed"


def test_names():
    assert name_similarity("UART_Status", "uartStatus") == 1
    assert name_similarity("abc", "abd") == pytest.approx(2 / 3)
    assert name_similarity(None, None) == name_similarity("", "x") == 0


@pytest.mark.parametrize("a,b,expected", [
    ("CAN", "CAN", 1), ("UART", "CAN", 0), ("UNKNOWN", "UNKNOWN", 0),
    ("UNKNOWN", "CAN", 0), (None, "CAN", 0), ("int", "int", 1),
    ("int", "float", 0), (None, None, 0), ("int", None, 0), ("unknown", "unknown", 0),
])
def test_known_metadata(a, b, expected):
    assert known_equal(a, b) == known_equal(b, a) == expected


@pytest.mark.parametrize("a,b,expected", [
    (["speed"], ["Speed"], 1), (["speed", "temperature"], ["speed", "pressure"], 1/3),
    ([], [], 0), ([], ["speed"], 0), (["a_b", "aB", "x"], ["A B"], 0.5),
])
def test_fields(a, b, expected):
    assert field_similarity(a, b) == expected


def test_weighted_rounding():
    interfaces, functions = demo()
    i, f = interfaces[0], functions[0]
    i.fields = ["speed", "temperature"]
    f.fields = ["speed", "pressure"]
    assert contributions(i, f) == pytest.approx(
        dict(name=.4, protocol=.3, data_type=.2, fields=.1/3))
    assert similarity_matrix([i], [f]) == {"I1": {"F1": .9333}}
    i.data_type = None
    i.protocol = "UNKNOWN"
    i.fields = []
    assert similarity_matrix([i], [f])["I1"]["F1"] == .4
    assert match_interfaces([i], [f], "exact")[0].status == "unmatched"


@pytest.mark.parametrize("score,status", [
    (.4999, "unmatched"), (.50, "review"), (.7499, "review"), (.75, "matched"), (1., "matched"),
])
def test_boundary(score, status):
    record, = assign({"I1": {"F1": score}})
    assert record.status == status
    assert (record.function_id, record.score) == (
        (None, None) if status == "unmatched" else ("F1", score))


def test_costs():
    assert cost_matrix({"I": {"A": .4999, "B": .5, "C": 1.}}) == [[20000, 5000, 0, 10000]]


@pytest.mark.parametrize("method", ["exact", "greedy", "hungarian"])
def test_fixture(method):
    interfaces, functions = demo()
    result = match_interfaces(interfaces[::-1], functions[::-1], method)
    assert result == [
        Mapping(interface_id="I1", function_id="F1", score=1., status="matched"),
        Mapping(interface_id="I2", function_id="F2", score=1., status="matched"),
    ]
    assert (interfaces, functions) == demo()


def test_exact_requires_equal_normalized_name():
    interfaces, functions = demo()
    functions[0].name = "can_speed_extra"
    assert match_interfaces(interfaces, functions, "exact")[0].score is None
    assert match_interfaces(interfaces, functions)[0].function_id == "F1"


@pytest.mark.parametrize("method", ["exact", "greedy", "hungarian"])
def test_duplicate_labels_and_ties(method):
    interfaces, functions = demo()
    interfaces[1] = interfaces[0].model_copy(update={"id": "I9"})
    functions[1] = functions[0].model_copy(update={"id": "F8"})
    result = match_interfaces(interfaces, functions, method)
    assert result == match_interfaces(interfaces[::-1], functions[::-1], method)
    assert [m.interface_id for m in result] == ["I1", "I9"]
    assert {m.function_id for m in result} == {"F1", "F8"}


def test_empty():
    interfaces, functions = demo()
    assert match_interfaces([], functions) == []
    assert match_interfaces([], []) == []
    assert match_interfaces(interfaces, []) == [
        Mapping(interface_id=i.id, function_id=None, score=None, status="unmatched")
        for i in interfaces
    ]


def test_greedy_loses():
    scores = {"I1": {"F1": .90, "F2": .85}, "I2": {"F1": .88, "F2": .55}}
    greedy = assign(scores, greedy=True)
    optimal = assign(scores)
    assert [m.function_id for m in greedy] == ["F1", "F2"]
    assert [m.function_id for m in optimal] == ["F2", "F1"]
    assert total(greedy) == pytest.approx(1.45)
    assert total(optimal) == pytest.approx(1.73)


@pytest.mark.parametrize("height,width", [(1, 3), (3, 1), (2, 2), (2, 3), (3, 2)])
def test_optimality(height, width):
    """Enumerate all small matrices over three scores and every legal assignment."""
    rows = [f"I{i}" for i in range(height)]
    cols = [f"F{j}" for j in range(width)]
    choices = []
    for candidate in product([None, *cols], repeat=height):
        used = [f for f in candidate if f is not None]
        if len(used) == len(set(used)):
            choices.append([(i, f) for i, f in zip(rows, candidate) if f is not None])

    for values in product([.4999, .5, .97], repeat=height * width):
        stream = iter(values)
        scores = {i: {f: next(stream) for f in cols} for i in rows}
        best = max(sum(scores[i][f] for i, f in pairs) for pairs in choices
                   if all(scores[i][f] >= .5 for i, f in pairs))
        result = assign(scores)
        assert [m.interface_id for m in result] == rows
        assigned = [m.function_id for m in result if m.function_id is not None]
        assert len(assigned) == len(set(assigned))
        assert total(result) == pytest.approx(best)
