"""Contract, dispatch and state independence."""
from typing import get_args

import pytest

from shared.models import Kind
from t4.policies import engine, observations
from t4.policies.models import PolicyInputs


def test_order_and_shared_kinds():
    expected = "AUTHORIZATION LENGTH FRESHNESS DEBUG_LOCK INTEGRITY INPUT_RANGE".split()
    assert set(get_args(Kind)) == set(expected)
    assert [o.kind for o in engine.evaluate_all(PolicyInputs())] == expected


def test_invalid_dispatch():
    for kind in ("OTHER", "authorization", None, []):
        with pytest.raises(ValueError):
            engine.evaluate_policy(kind, PolicyInputs())
    with pytest.raises(TypeError):
        engine.evaluate_policy("LENGTH", {"size_within_policy": True})


def test_dispatch_calls_only_selected_rule(monkeypatch):
    def unexpected(*args):
        pytest.fail("Unexpected rule call")
    mapping = dict(engine.RULES)
    mapping["LENGTH"] = ("size_within_policy", unexpected)
    monkeypatch.setattr(engine, "RULES", mapping)
    assert engine.evaluate_policy("FRESHNESS", PolicyInputs(fresh=False)).outcome == "REJECT"


def test_no_fixture_or_reference_lookup(monkeypatch):
    def unavailable(*args, **kwargs):
        pytest.fail("File access during policy evaluation")
    with monkeypatch.context() as patch:
        patch.setattr(observations, "REFERENCE", ())
        patch.setattr("builtins.open", unavailable)
        patch.setattr("pathlib.Path.open", unavailable)
        rows = engine.evaluate_all(PolicyInputs(image_approved=False))
    assert [r.outcome for r in rows] == ["ACCEPT"] * 3 + ["LOCKED", "REJECT", "ACCEPT"]


def test_no_history_or_mutable_dispatch():
    profile = PolicyInputs()
    first = engine.evaluate_all(profile)
    engine.evaluate_all(PolicyInputs(*([False] * 6)))
    assert engine.evaluate_all(profile) == first
    with pytest.raises(TypeError):
        engine.RULES["LENGTH"] = None
