"""Order observations by append position even when the monotonic clock ties."""
from collections import Counter
from statistics import mean, median, stdev
from time import perf_counter_ns

from .models import CommunicationSummary, SimulationEvent, SimulationRun, SyntheticReading


class Recorder:
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.events: list[SimulationEvent] = []
        self.start = perf_counter_ns()

    def add(self, category: str, source: str, destination: str | None, description: str,
            reading: SyntheticReading | None = None, *, status: str = "observed",
            sequence: int | None = None) -> None:
        self.events.append(SimulationEvent(
            self.run_id, len(self.events)+1, perf_counter_ns()-self.start, category,
            source, destination, reading.sequence if reading else sequence,
            reading.value if reading else None, description, status))

    def summary(self, requested: int, durations: list[int]) -> CommunicationSummary:
        counts = Counter(e.category for e in self.events)
        shown = [e.value for e in self.events if e.category=="DISPLAY_UPDATED"]
        return CommunicationSummary(
            requested, counts["SENSOR_SENT"], counts["GATEWAY_RECEIVED"],
            counts["GATEWAY_FORWARDED"], counts["DISPLAY_RECEIVED"], len(shown),
            len(durations), counts["TIMEOUT"], counts["EXECUTION_ERROR"],
            shown[-1] if shown else None, len(durations)/requested if requested else None,
            self.events[-1].elapsed_ns, tuple(durations))


def aggregate(runs: list[SimulationRun]) -> dict:
    times = [r.summary.elapsed_ns/1e6 for r in runs]
    total = sum(r.summary.requested for r in runs)
    done = sum(r.summary.completed for r in runs)
    complete = sum(r.status=="complete" for r in runs)
    return dict(runs=len(runs), complete=complete, incomplete=len(runs)-complete,
                requested=total, completed=done, rate=done/total if total else None,
                timeouts=sum(r.summary.timeouts for r in runs),
                errors=sum(r.summary.errors for r in runs),
                unique_runs=len({r.run_id for r in runs}),
                unique_channels=len({r.channel for r in runs}),
                opened=sum(r.opened for r in runs), closed=sum(r.closed for r in runs),
                histories_matching=sum(tuple((x.sequence,x.value) for x in r.history)
                                       ==tuple(enumerate(r.inputs,1)) for r in runs),
                min_ms=min(times,default=None), max_ms=max(times,default=None),
                mean_ms=mean(times) if times else None, median_ms=median(times) if times else None,
                sample_sd_ms=stdev(times) if len(times)>1 else None)
