"""Immutable internal values. No shared case or verdict is constructed."""
from dataclasses import dataclass, fields
from typing import Literal
from shared.models import Kind

Outcome = Literal["ACCEPT", "REJECT", "LOCKED", "UNLOCKED"]
GATEWAY = "Simulated gateway policy"
LOCAL = "Simulated local ECU state"


def require_bool(name: str, value: bool) -> None:
    """Require a native Boolean, including for direct rule calls."""
    if type(value) is not bool:
        raise TypeError(f"{name} must be bool, got {type(value).__name__}")


@dataclass(frozen=True, slots=True)
class PolicyInputs:
    authorized: bool = True
    size_within_policy: bool = True
    fresh: bool = True
    debug_locked: bool = True
    image_approved: bool = True
    value_in_range: bool = True

    def __post_init__(self):
        for field in fields(self):
            require_bool(field.name, getattr(self, field.name))


@dataclass(frozen=True, slots=True)
class Observation:
    kind: Kind
    condition: str
    state: bool
    outcome: Outcome
    reason: str
    origin: str
    limitation: str

    @property
    def explanation(self) -> str:
        """Describe the exact evaluated branch and its provenance."""
        return (f"{self.kind} • {self.condition} = {self.state} → {self.outcome}. "
                f"{self.reason} Origin: {self.origin}. {self.limitation}")
