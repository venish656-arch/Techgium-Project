"""Design prompts for two fictional routes. Ratings are illustrative, not measured."""

from typing import NamedTuple

from shared.models import Architecture, Case, Kind, Mapping, Threat


class _Rule(NamedTuple):
    stride: str
    title: str
    likelihood: int
    impact: int
    control: str
    kind: Kind | None = None


# Exact fictional source, destination, protocol and required field.
# Gateway image and audit prompts belong to the sensor route in this demo.
_POLICIES = {
    ("Sensor ECU", "Gateway ECU", "CAN", "speed"): (
        _Rule("S", "Sender identity requires review", 3, 4, "Check authorization", "AUTHORIZATION"),
        _Rule("D", "Message length policy requires review", 2, 3, "Enforce the defined length", "LENGTH"),
        _Rule("S", "Duplicate message policy requires review", 3, 3, "Check freshness", "FRESHNESS"),
        _Rule("T", "Gateway image integrity policy requires review", 2, 5,
              "Require approved images", "INTEGRITY"),
        _Rule("T", "Value range requires review", 2, 2, "Check value bounds", "INPUT_RANGE"),
        _Rule("R", "Gateway audit trail requires review", 2, 2, "Log decisions"),
    ),
    ("Debug Console", "Gateway ECU", "UART", "status"): (
        _Rule("I", "Debug access requires review", 2, 4, "Keep debug access locked", "DEBUG_LOCK"),
        _Rule("E", "Debug permissions require review", 2, 4, "Limit privileged actions"),
    ),
}


def risk_score(likelihood: int, impact: int) -> int:
    """Multiply two strict integer ratings. Booleans are not ratings."""
    for value in (likelihood, impact):
        if type(value) is not int or not 1 <= value <= 5:
            raise ValueError("Ratings must be integers from 1 to 5")
    return likelihood * impact


def severity(risk: int) -> str:
    """Classify a score locally without extending the shared Threat model."""
    if type(risk) is not int or not 1 <= risk <= 25:
        raise ValueError("Risk must be an integer from 1 to 25")
    if risk <= 4:
        return "low"
    if risk <= 9:
        return "medium"
    if risk <= 16:
        return "high"
    return "critical"


def generate_reviews(architecture: Architecture, mappings: list[Mapping]
                     ) -> tuple[list[Threat], list[Case]]:
    """Review interfaces, never functions. Mapping coverage is required even for unmatched rows."""
    interface_ids = {i.id for i in architecture.interfaces}
    if len(mappings) != len(interface_ids) or {m.interface_id for m in mappings} != interface_ids:
        raise ValueError("Expected one mapping per interface")

    names = {c.id: c.name for c in architecture.components}
    reviews: list[Threat] = []
    cases: list[Case] = []
    for interface in sorted(architecture.interfaces, key=lambda i: i.id):
        route = (names[interface.source_id], names[interface.target_id], interface.protocol)
        for context, rules in _POLICIES.items():
            if route != context[:3] or context[3] not in interface.fields:
                continue
            for rule in rules:
                review = Threat(
                    id=f"H{len(reviews) + 1}", interface_id=interface.id,
                    stride=rule.stride, title=rule.title, control=rule.control,
                    likelihood=rule.likelihood, impact=rule.impact,
                    risk=risk_score(rule.likelihood, rule.impact), cwe=None,
                )
                reviews.append(review)
                if rule.kind is not None:
                    cases.append(Case(
                        id=f"K{len(cases) + 1}", threat_id=review.id, kind=rule.kind,
                        expected="LOCKED" if rule.kind == "DEBUG_LOCK" else "REJECT",
                    ))
    return reviews, cases
