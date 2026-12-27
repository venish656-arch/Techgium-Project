"""Internal records. The shared validation contract is deliberately separate."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SyntheticReading:
    sequence: int
    value: int


@dataclass(frozen=True)
class SimulationEvent:
    run_id: str
    event_id: int
    elapsed_ns: int
    category: str
    source: str
    destination: str | None
    sequence: int | None
    value: int | None
    description: str
    status: str


@dataclass(frozen=True)
class CommunicationSummary:
    requested: int
    sent: int
    received_gateway: int
    forwarded: int
    received_display: int
    updates: int
    completed: int
    timeouts: int
    errors: int
    final_value: int | None
    rate: float | None
    elapsed_ns: int
    reading_ns: tuple[int, ...]


@dataclass(frozen=True)
class SimulationRun:
    run_id: str
    channel: str
    inputs: tuple[int, ...]
    events: tuple[SimulationEvent, ...]
    history: tuple[SyntheticReading, ...]
    status: str
    opened: int
    closed: int
    summary: CommunicationSummary
