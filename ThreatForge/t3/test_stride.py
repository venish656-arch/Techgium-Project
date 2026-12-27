"""Offline review tests. Only tests use the sample Plan as a reference."""

from collections import Counter
from copy import deepcopy

import pytest

from shared.models import Architecture, Case, Mapping, Plan, Threat, check_plan
from shared.samples import sample, sources
from t3.matcher import match_interfaces
from t3.parser import parse_sources
from t3.stride import generate_reviews, risk_score, severity


@pytest.mark.parametrize("likelihood,impact,expected", [(1, 1, 1), (5, 5, 25), (3, 4, 12)])
def test_risk(likelihood, impact, expected):
    assert risk_score(likelihood, impact) == expected


@pytest.mark.parametrize("bad", [0, 6, -1, 2.0, "3", None, True])
@pytest.mark.parametrize("first", [True, False])
def test_invalid_rating(bad, first):
    with pytest.raises(ValueError):
        risk_score(bad, 3) if first else risk_score(3, bad)


@pytest.mark.parametrize("risk,band", [
    (1, "low"), (4, "low"), (5, "medium"), (9, "medium"),
    (10, "high"), (16, "high"), (17, "critical"), (25, "critical"),
])
def test_severity(risk, band):
    assert severity(risk) == band


@pytest.mark.parametrize("bad", [0, 26, False, "5", 4.5])
def test_invalid_severity(bad):
    with pytest.raises(ValueError):
        severity(bad)


def demo():
    """Compute the temporary plan from source text and architectural metadata."""
    architecture = sample(Architecture)
    inputs = sources()
    functions = parse_sources(inputs)
    mappings = match_interfaces(architecture.interfaces, functions)
    threats, cases = generate_reviews(architecture, mappings)
    plan = Plan(version="1.0", functions=functions, mappings=mappings, threats=threats,
                cases=cases, warnings=[])
    return architecture, check_plan(architecture, inputs, plan)


def test_pipeline():
    architecture, plan = demo()
    assert len(architecture.interfaces) == 2
    assert {f.id: (f.name, f.line) for f in plan.functions} == {
        "F1": ("can_speed", 3), "F2": ("uart_status", 4)}
    assert {m.interface_id: (m.function_id, m.score, m.status) for m in plan.mappings} == {
        "I1": ("F1", 1., "matched"), "I2": ("F2", 1., "matched")}
    assert len(plan.threats) == len({t.id for t in plan.threats}) == 8
    assert len({(t.interface_id, t.title) for t in plan.threats}) == 8
    assert Counter(t.stride for t in plan.threats) == Counter("SSDTTRIE")
    for t in plan.threats:
        assert isinstance(t, Threat) and t.interface_id in {"I1", "I2"}
        assert t.control.strip() and t.cwe is None
        assert t.risk == t.likelihood * t.impact


def test_case_links():
    _, plan = demo()
    reviews = {t.id: t for t in plan.threats}
    assert len(plan.cases) == len({c.id for c in plan.cases}) == 6
    assert len({c.threat_id for c in plan.cases}) == 6
    assert {c.kind: c.expected for c in plan.cases} == {
        "AUTHORIZATION": "REJECT", "LENGTH": "REJECT", "FRESHNESS": "REJECT",
        "DEBUG_LOCK": "LOCKED", "INTEGRITY": "REJECT", "INPUT_RANGE": "REJECT"}
    for c in plan.cases:
        assert isinstance(c, Case) and c.threat_id in reviews
        assert set(c.model_dump()) == {"id", "threat_id", "kind", "expected"}
    untested = reviews.keys() - {c.threat_id for c in plan.cases}
    assert {reviews[key].title for key in untested} == {
        "Gateway audit trail requires review", "Debug permissions require review"}


def test_reference_relationships():
    def links(plan):
        by_threat = {c.threat_id: c.kind for c in plan.cases}
        return {(t.interface_id, t.stride, t.title, t.likelihood, t.impact, t.control,
                 by_threat.get(t.id)) for t in plan.threats}

    _, plan = demo()
    assert links(plan) == links(sample(Plan))


def test_stability_and_preservation():
    a, plan = demo()
    original = deepcopy((a, plan))
    expected = (plan.threats, plan.cases)
    assert generate_reviews(a, plan.mappings) == expected
    assert (a, plan) == original
    a.interfaces.reverse()
    a.components.reverse()
    assert generate_reviews(a, plan.mappings[::-1]) == expected


@pytest.mark.parametrize("status", ["unmatched", "review"])
def test_no_function_claim(status):
    a, plan = demo()
    m = Mapping(interface_id="I1", status=status,
                function_id="F1" if status == "review" else None,
                score=.6 if status == "review" else None)
    mappings = [m] + [x for x in plan.mappings if x.interface_id != "I1"]
    reviews, cases = generate_reviews(a, mappings)
    assert (reviews, cases) == (plan.threats, plan.cases)
    assert all("function_id" not in t.model_dump() for t in reviews)
    plan.mappings = mappings
    assert check_plan(a, sources(), plan) == plan


def test_renamed_duplicate_labels_and_new_ids():
    a = sample(Architecture)
    sensor = next(i for i in a.interfaces if i.protocol == "CAN")
    sensor.fields.append("speed")
    sensor.name = "Synthetic reading"
    a.interfaces = [sensor.model_copy(update={"id": key}) for key in ("X9", "X2")]
    mappings = match_interfaces(a.interfaces, [])
    reviews, cases = generate_reviews(a, mappings)
    assert Counter(t.interface_id for t in reviews) == {"X9": 6, "X2": 6}
    assert len({t.id for t in reviews}) == 12
    assert len({c.id for c in cases}) == 10
    assert len({(t.interface_id, t.title) for t in reviews}) == 12


@pytest.mark.parametrize("change", ["protocol", "fields", "destination", "source"])
def test_unsupported_context(change):
    a = sample(Architecture)
    for i in a.interfaces:
        if change == "protocol":
            i.protocol = "UNKNOWN"
        elif change == "fields":
            i.fields = []
        elif change == "destination":
            i.target_id = i.source_id
        else:
            i.source_id = i.target_id
    assert generate_reviews(a, match_interfaces(a.interfaces, [])) == ([], [])


def test_empty_and_invalid_coverage():
    a, plan = demo()
    with pytest.raises(ValueError):
        generate_reviews(a, [])
    with pytest.raises(ValueError):
        generate_reviews(a, [plan.mappings[0]] * 2)
    a.interfaces = []
    assert generate_reviews(a, []) == ([], [])
