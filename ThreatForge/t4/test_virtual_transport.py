import pytest
from can.interfaces.virtual import VirtualBus, channels
from t4.simulation import transport
from t4.simulation.models import SyntheticReading
from t4.simulation.transport import LocalChannel, Category, send, receive


def test_virtual_only_and_no_echo(monkeypatch):
    monkeypatch.setenv("CAN_INTERFACE","unused-config")
    channel = LocalChannel()
    with channel.connect() as endpoints:
        assert len(set(map(id,endpoints)))==3
        assert all(type(bus) is VirtualBus and bus.channel_id==channel.name for bus in endpoints)
        send(endpoints[0],Category.READING,SyntheticReading(1,20))
        assert endpoints[0].recv(timeout=0) is None
        assert receive(endpoints[1],Category.READING)==SyntheticReading(1,20)
    assert channel.opened==channel.closed==3
    assert channel.name not in channels


def test_coexisting_channels_are_independent():
    first,second = LocalChannel(),LocalChannel()
    with first.connect() as a, second.connect() as b:
        assert first.name!=second.name
        send(a[0],Category.READING,SyntheticReading(1,25))
        assert b[1].recv(timeout=0) is None
        assert b[2].recv(timeout=0) is None
    with pytest.raises(RuntimeError):
        with first.connect():
            pytest.fail("Should reject channel reuse")


def test_timeout_uses_finite_wait():
    waits=[]
    class Quiet:
        def recv(self,timeout):
            waits.append(timeout)
            return None
    with pytest.raises(TimeoutError,match="READING"):
        receive(Quiet(),Category.READING)
    assert waits==[transport.TIMEOUT] and 0<waits[0]<1


def test_partial_setup_cleanup(monkeypatch):
    channel = LocalChannel()
    def factory(**kwargs):
        if channel.opened==2:
            raise RuntimeError("local initialization")
        return VirtualBus(**kwargs)
    monkeypatch.setattr(transport,"VirtualBus",factory)
    with pytest.raises(RuntimeError,match="initialization"):
        with channel.connect():
            pytest.fail("unexpected successful initialization")
    assert channel.closed==channel.opened==2 and channel.name not in channels


def test_exception_unwinds_all_endpoints():
    channel=LocalChannel()
    with pytest.raises(AssertionError,match="early"):
        with channel.connect():
            raise AssertionError("early exit")
    assert channel.closed==3 and channel.name not in channels
