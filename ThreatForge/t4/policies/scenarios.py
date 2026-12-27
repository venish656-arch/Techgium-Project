"""Stable identities follow the declared input order. One means true."""
from dataclasses import asdict, astuple
from itertools import product
from .engine import evaluate_all
from .models import PolicyInputs

NAMED = (
    ("S111111", "Ordinary conditions"),
    ("S011111", "Permission absent"),
    ("S101111", "Size outside policy"),
    ("S110111", "Freshness absent"),
    ("S111011", "Local lock clear"),
    ("S111101", "Image unapproved"),
    ("S111110", "Outside bounds"),
    ("S010101", "Permission, freshness and approval absent"),
    ("S000000", "All conditions false"),
)


def states() -> list[PolicyInputs]:
    """Create new input objects for the complete Boolean space."""
    return [PolicyInputs(*bits) for bits in product((True, False), repeat=6)]


def identity(inputs: PolicyInputs) -> str:
    """Produce a stable, order-independent lookup key for a profile."""
    return "S" + "".join("1" if value else "0" for value in astuple(inputs))


def record(inputs: PolicyInputs) -> dict:
    """Attach context to observations without changing the engine records."""
    key = identity(inputs)
    rows = [dict(scenario=key, observation_id=f"{key}:{obs.kind}", **asdict(obs),
                 explanation=obs.explanation) for obs in evaluate_all(inputs)]
    outcomes = [row["outcome"] for row in rows]
    return dict(id=key, name=dict(NAMED).get(key), inputs=asdict(inputs), observations=rows,
                accepted=outcomes.count("ACCEPT"), rejected=outcomes.count("REJECT"),
                lock=next(row["outcome"] for row in rows if row["kind"]=="DEBUG_LOCK"))
