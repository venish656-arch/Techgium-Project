"""Bind one native M6 reading to one isolated case."""
from dataclasses import dataclass
from ..policies import engine
from ..policies.models import PolicyInputs, Observation, LOCAL, GATEWAY
from ..policies.scenarios import identity


@dataclass(frozen=True)
class Reading:
    scenario: str
    kind: str
    actual: str
    origin: str
    explanation: str
    synthetic: bool = False


def scenario(kind):
    field = engine.RULES[kind][0]
    inputs = PolicyInputs(**{field: kind == "DEBUG_LOCK"})
    return identity(inputs), inputs, field


def acquire(case):
    key, inputs, field = scenario(case.kind)
    rows = engine.evaluate_all(inputs)
    obs, = [o for o in rows if o.kind == case.kind]
    origin = LOCAL if case.kind in ("DEBUG_LOCK", "INTEGRITY") else GATEWAY
    if (type(obs) is not Observation or obs.condition != field or obs.state is not getattr(inputs, field)
            or obs.origin != origin or not obs.reason.strip() or not obs.limitation.strip()):
        raise ValueError("Invalid observation")
    return Reading(key, case.kind, obs.outcome, obs.origin, obs.explanation)


def checked(case, provider):
    key, _, _ = scenario(case.kind)
    allowed = ("LOCKED", "UNLOCKED") if case.kind == "DEBUG_LOCK" else ("ACCEPT", "REJECT")
    try:
        row = provider(case)
        if (type(row) is Reading and row.kind == case.kind and row.scenario == key
                and type(row.actual) is str and row.actual in allowed
                and type(row.synthetic) is bool and all(type(t) is str and t.strip()
                and not any(c in t for c in "<>") for t in (row.origin, row.explanation))):
            return row
    except Exception:
        # Only the acquisition boundary is recoverable. Never export exception text.
        pass
    return Reading(key, case.kind, "ERROR", "Unavailable",
                   "Missing, invalid or unavailable observation.")
