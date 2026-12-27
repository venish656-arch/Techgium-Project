"""Two fictional categories on one shared in-process broadcast channel."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from enum import IntEnum
from struct import Struct
from uuid import uuid4

from can import Message
from can.interfaces.virtual import VirtualBus
from .models import SyntheticReading

TIMEOUT = 0.05
PAIR = Struct(">II")


class Category(IntEnum):
    READING = 1
    FORWARDED = 2


@dataclass
class LocalChannel:
    name: str = field(default_factory=lambda: "comfort-"+uuid4().hex, init=False)
    opened: int = field(default=0, init=False)
    closed: int = field(default=0, init=False)

    def _close(self, endpoint: VirtualBus) -> None:
        endpoint.shutdown()
        self.closed += 1

    @contextmanager
    def connect(self):
        if self.opened:
            raise RuntimeError("Use a fresh channel for each run")
        with ExitStack() as stack:
            endpoints = []
            for _ in range(3):
                bus = VirtualBus(channel=self.name, receive_own_messages=False)
                stack.callback(self._close, bus)
                self.opened += 1
                endpoints.append(bus)
            yield tuple(endpoints)


def send(bus: VirtualBus, category: Category, reading: SyntheticReading) -> None:
    payload = PAIR.pack(reading.sequence, reading.value)
    bus.send(Message(arbitration_id=int(category), is_extended_id=False, data=payload),
             timeout=TIMEOUT)


def receive(bus: VirtualBus, category: Category) -> SyntheticReading:
    # Display may first see the original broadcast. At most two queued copies
    # are relevant in one ordinary sequential cycle.
    for _ in range(2):
        message = bus.recv(timeout=TIMEOUT)
        if message is None:
            break
        if message.arbitration_id == category:
            return SyntheticReading(*PAIR.unpack(message.data))
    raise TimeoutError(f"No {category.name} observation")
