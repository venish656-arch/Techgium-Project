"""Independent expectations for direct rule calls."""
from dataclasses import FrozenInstanceError, astuple, fields

import pytest

from t4.policies import rules
from t4.policies.models import PolicyInputs


def test_ordinary_and_immutable():
    profile = PolicyInputs()
    assert astuple(profile) == (True,) * 6
    with pytest.raises(FrozenInstanceError):
        profile.fresh = False
    with pytest.raises(FrozenInstanceError):
        rules.debug_lock(True).state = False


def test_no_boolean_coercion():
    for field in fields(PolicyInputs):
        for value in (0, 1, "True", "false", None, [], 0.0):
            with pytest.raises(TypeError, match=field.name):
                PolicyInputs(**{field.name: value})


@pytest.mark.parametrize("rule,kind,field,phrase", [
    (rules.authorization, "AUTHORIZATION", "authorized", "permission"),
    (rules.length, "LENGTH", "size_within_policy", "size"),
    (rules.freshness, "FRESHNESS", "fresh", "freshness"),
    (rules.debug_lock, "DEBUG_LOCK", "debug_locked", "lock flag"),
    (rules.integrity, "INTEGRITY", "image_approved", "image"),
    (rules.input_range, "INPUT_RANGE", "value_in_range", "bounds"),
])
def test_rule_branches(rule, kind, field, phrase):
    with pytest.raises(TypeError):
        rule(1)
    for value in (True, False):
        obs = rule(value)
        assert (obs.kind, obs.condition) == (kind, field)
        assert obs.state is value
        assert phrase in obs.reason
        expected = "ACCEPT" if value else "REJECT"
        if kind == "DEBUG_LOCK":
            expected = "LOCKED" if value else "UNLOCKED"
            assert obs.reason.endswith("set." if value else "clear.")
        elif kind == "INTEGRITY":
            assert obs.reason.endswith(" approved." if value else " unapproved.")
        else:
            assert obs.reason.endswith(" is satisfied." if value else " is not satisfied.")
        assert obs.outcome == expected
        local = kind in {"INTEGRITY", "DEBUG_LOCK"}
        assert obs.origin == ("Simulated local ECU state" if local else "Simulated gateway policy")
        for part in (kind, field, str(value), expected, obs.reason, obs.origin, obs.limitation):
            assert part and part in obs.explanation
