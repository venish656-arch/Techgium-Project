"""Dispatch one independent rule per shared case kind."""
from types import MappingProxyType
from shared.models import Kind
from . import rules
from .models import Observation, PolicyInputs

RULES = MappingProxyType({
    "AUTHORIZATION": ("authorized", rules.authorization),
    "LENGTH": ("size_within_policy", rules.length),
    "FRESHNESS": ("fresh", rules.freshness),
    "DEBUG_LOCK": ("debug_locked", rules.debug_lock),
    "INTEGRITY": ("image_approved", rules.integrity),
    "INPUT_RANGE": ("value_in_range", rules.input_range),
})


def evaluate_policy(kind: Kind, inputs: PolicyInputs) -> Observation:
    """Pass only the relevant flag to the selected rule."""
    if not isinstance(kind, str) or kind not in RULES:
        raise ValueError(f"Unsupported policy kind: {kind!r}")
    if not isinstance(inputs, PolicyInputs):
        raise TypeError("Expected PolicyInputs")
    field, rule = RULES[kind]
    return rule(getattr(inputs, field))


def evaluate_all(inputs: PolicyInputs) -> tuple[Observation, ...]:
    """Evaluate in the stable order of the six shared kinds."""
    return tuple(evaluate_policy(kind, inputs) for kind in RULES)
