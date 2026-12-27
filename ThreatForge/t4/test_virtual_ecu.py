import pytest
from can.interfaces.virtual import channels
from t4.simulation.components import Sensor, Gateway, Display
from t4.simulation.evidence import Recorder
from t4.simulation.models import SyntheticReading
from t4.simulation.scenario import run_happy_path
from t4.simulation.transport import Category, LocalChannel, send


def test_sensor_broadcast_cannot_update_display():
    log=Recorder("local")
    with LocalChannel().connect() as (a,b,c):
        display=Display(c,log)
        Sensor(a,log).transmit(1,19)
        with pytest.raises(TimeoutError):
            display.update()
        assert display.latest is None and not display.history
        assert [e.category for e in log.events]==["SENSOR_SENT"]
        Gateway(b,log).relay()
        display.update()
        assert display.latest==SyntheticReading(1,19)


def test_display_uses_forwarded_data_only():
    log=Recorder("local")
    with LocalChannel().connect() as (a,b,c):
        display=Display(c,log)
        send(a,Category.READING,SyntheticReading(1,18))
        send(b,Category.FORWARDED,SyntheticReading(2,24))
        display.update()
        assert display.history==[SyntheticReading(2,24)]
        assert log.events[0].sequence==2 and log.events[0].value==24


def test_repeated_measurements_preserve_identity():
    r=run_happy_path([20,20,22,20])
    assert [(v.sequence,v.value) for v in r.history]==list(enumerate(r.inputs,1))
    assert r.summary.completed==4 and r.status=="complete"
    assert r.summary.final_value==20


def test_independent_restarts():
    a,b=run_happy_path([19]),run_happy_path([25])
    assert a.channel!=b.channel and a.run_id!=b.run_id
    assert a.history==(SyntheticReading(1,19),)
    assert b.history==(SyntheticReading(1,25),)
    assert not {a.channel,b.channel}.intersection(channels)


def test_empty_scenario():
    r=run_happy_path([])
    assert r.status=="empty" and r.summary.rate is None
    assert not r.history and r.summary.final_value is None
    assert [e.category for e in r.events]==["RUN_STARTED","RUN_COMPLETED"]
    assert r.opened==r.closed==3


def test_transport_failure_no_sent_event(monkeypatch):
    def unavailable(*args):
        raise RuntimeError("local send unavailable")
    monkeypatch.setattr("t4.simulation.components.send",unavailable)
    r=run_happy_path()
    assert r.status=="incomplete" and r.summary.errors==1
    assert r.summary.sent==r.summary.received_gateway==r.summary.received_display==0
    assert r.closed==3 and r.channel not in channels
    assert "unavailable" in r.events[-2].description


def test_gateway_timeout_preserves_prior_history(monkeypatch):
    from t4.simulation import components
    real=components.receive
    def observe(endpoint,category):
        if category==Category.READING and len(calls)==1:
            raise TimeoutError("no reading")
        if category==Category.READING:
            calls.append(category)
        return real(endpoint,category)
    calls=[]
    monkeypatch.setattr(components,"receive",observe)
    r=run_happy_path([21,22])
    assert r.summary.sent==2 and r.summary.timeouts==1 and r.summary.errors==0
    assert r.summary.received_gateway==r.summary.forwarded==r.summary.updates==1
    assert r.summary.final_value==21 and r.summary.rate==.5
    assert r.closed==3 and r.events[-2].sequence==2
