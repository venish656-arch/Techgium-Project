from dataclasses import asdict
import csv
import json

from t4.simulation.evidence import Recorder, aggregate
from t4.simulation.scenario import run_happy_path
from t4.demo.build import write_csv


def test_event_identity_and_order():
    run=run_happy_path()
    operations=["SENSOR_SENT","GATEWAY_RECEIVED","GATEWAY_FORWARDED",
                "DISPLAY_RECEIVED","DISPLAY_UPDATED"]
    assert [e.category for e in run.events]==["RUN_STARTED"]+operations*5+["RUN_COMPLETED"]
    for j,e in enumerate(run.events,1):
        assert e.run_id==run.run_id and e.event_id==j
        if j not in (1,27):
            assert e.sequence==(j-2)//5+1
            assert e.value==run.inputs[e.sequence-1]
    times=[e.elapsed_ns for e in run.events]
    assert min(times)>=0 and times==sorted(times)
    assert run.summary.elapsed_ns==times[-1]
    assert len(run.summary.reading_ns)==5
    assert all(0<=n<=times[-1] for n in run.summary.reading_ns)


def test_clock_ties_preserve_order(monkeypatch):
    monkeypatch.setattr("t4.simulation.evidence.perf_counter_ns",lambda:15)
    log=Recorder("test")
    for _ in range(2):
        log.add("STEP","local",None,"observation")
    assert [(e.event_id,e.elapsed_ns) for e in log.events]==[(1,0),(2,0)]


def test_summary_tracks_each_distinct_operation():
    s=run_happy_path([19,22,25]).summary
    assert s.sent==s.received_gateway==s.forwarded==3
    assert s.received_display==s.updates==s.completed==s.requested==3
    assert s.rate==1 and s.timeouts==s.errors==0 and s.final_value==25


def test_display_timeout_no_invented_value(monkeypatch):
    def absent(self):
        raise TimeoutError("no observation")
    monkeypatch.setattr("t4.simulation.components.Display.update",absent)
    r=run_happy_path([19])
    assert r.summary.timeouts==1 and r.summary.errors==0
    assert r.summary.forwarded==1 and r.summary.received_display==r.summary.updates==0
    assert r.summary.final_value is None and not r.history
    assert r.events[-2].category=="TIMEOUT" and r.summary.rate==0
    assert aggregate([r])["incomplete"]==1


def test_reliability_statistics():
    runs=[run_happy_path() for _ in range(3)]
    stats=aggregate(runs)
    assert stats["complete"]==stats["unique_runs"]==stats["unique_channels"]==3
    assert stats["opened"]==stats["closed"]==9 and stats["histories_matching"]==3
    assert stats["min_ms"]<=stats["median_ms"]<=stats["max_ms"]
    assert stats["sample_sd_ms"]>=0
    assert aggregate(runs[:1])["sample_sd_ms"] is None
    assert aggregate([])["rate"] is None


def test_csv_roundtrip_and_safe_cells(tmp_path):
    p=tmp_path/"event.csv"
    event=asdict(run_happy_path([23]).events[1])
    assert json.loads(json.dumps(event))==event
    write_csv(p,[event,dict(event,description='=example,"quoted"')])
    with p.open(encoding="utf-8-sig") as f:
        a,b=list(csv.DictReader(f))
    assert a=={k:str(v) for k,v in event.items()}
    assert b["description"].startswith("'=")
