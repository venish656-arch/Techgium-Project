"""Each component sees only its own endpoint and a shared observation log."""
from dataclasses import dataclass, field
from can.interfaces.virtual import VirtualBus
from .transport import Category, send, receive
from .models import SyntheticReading
from .evidence import Recorder


@dataclass
class Sensor:
    endpoint: VirtualBus
    log: Recorder

    def transmit(self, sequence: int, value: int) -> None:
        reading = SyntheticReading(sequence, value)
        send(self.endpoint, Category.READING, reading)
        self.log.add("SENSOR_SENT","Sensor","Gateway","Sent comfort reading",reading)


@dataclass
class Gateway:
    endpoint: VirtualBus
    log: Recorder

    def relay(self) -> None:
        reading = receive(self.endpoint, Category.READING)
        self.log.add("GATEWAY_RECEIVED","Sensor","Gateway","Observed sensor broadcast",reading)
        send(self.endpoint, Category.FORWARDED, reading)
        self.log.add("GATEWAY_FORWARDED","Gateway","Display","Forwarded value unchanged",reading)


@dataclass
class Display:
    endpoint: VirtualBus
    log: Recorder
    history: list[SyntheticReading] = field(default_factory=list)

    @property
    def latest(self) -> SyntheticReading | None:
        return self.history[-1] if self.history else None

    def update(self) -> None:
        reading = receive(self.endpoint, Category.FORWARDED)
        self.log.add("DISPLAY_RECEIVED","Gateway","Display","Observed gateway output",reading)
        self.history.append(reading)
        self.log.add("DISPLAY_UPDATED","Display",None,"Updated local display history",self.latest)
