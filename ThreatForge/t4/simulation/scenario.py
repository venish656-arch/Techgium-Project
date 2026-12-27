"""A sequential communication experiment independent of t4.adapter."""
from dataclasses import asdict
import json
from time import perf_counter_ns
from typing import Sequence
from uuid import uuid4

from .components import Sensor, Gateway, Display
from .evidence import Recorder
from .models import SyntheticReading, SimulationRun
from .transport import LocalChannel

DEFAULT = (21, 24, 24, 22, 26)


def run_happy_path(values: Sequence[int] = DEFAULT) -> SimulationRun:
    inputs = tuple(values)
    channel = LocalChannel()
    log = Recorder(uuid4().hex)
    log.add("RUN_STARTED","Scenario",None,"Starting isolated virtual channel")
    history = []
    durations = []
    sequence = None
    stage = "Setup"
    try:
        with channel.connect() as (tx, relay, rx):
            sensor, gateway, display = Sensor(tx,log), Gateway(relay,log), Display(rx,log)
            history = display.history
            for sequence,value in enumerate(inputs,1):
                stage = "Sensor"
                start = perf_counter_ns()
                sensor.transmit(sequence,value)
                stage = "Gateway"
                gateway.relay()
                stage = "Display"
                display.update()
                if display.latest != SyntheticReading(sequence,value):
                    raise RuntimeError("Observed sequence or value differs")
                durations.append(perf_counter_ns()-start)
            stage, sequence = "Shutdown", None
    except Exception as exc:
        kind = "TIMEOUT" if isinstance(exc,TimeoutError) else "EXECUTION_ERROR"
        log.add(kind,stage,None,f"{type(exc).__name__}: {exc}",status="interrupted",sequence=sequence)
        status = "incomplete"
    else:
        status = "complete" if inputs else "empty"
    log.add("RUN_COMPLETED","Scenario",None,
            f"{len(durations)} of {len(inputs)} readings complete. Closed {channel.closed} endpoints.",
            status=status)
    return SimulationRun(log.run_id,channel.name,inputs,tuple(log.events),tuple(history),
                         status,channel.opened,channel.closed,log.summary(len(inputs),durations))


if __name__=="__main__":
    run = run_happy_path()
    print(json.dumps(asdict(run),indent=2))
    raise SystemExit(0 if run.status=="complete" else 1)
