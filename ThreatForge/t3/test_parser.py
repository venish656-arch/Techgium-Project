"""Milestone 1 tests use only inert strings and the team's synthetic fixture."""

import pytest
from pydantic import ValidationError

from shared.models import Function, Source
from shared.samples import sources
from t3.parser import parse_sources


def test_demo() -> None:
    records = parse_sources(sources())
    assert all(isinstance(record, Function) for record in records)
    assert [record.model_dump() for record in records] == [
        dict(id="F1", name="can_speed", filename="demo.c", line=3,
             protocol="CAN", data_type="uint16_t", fields=["speed"]),
        dict(id="F2", name="uart_status", filename="demo.c", line=4,
             protocol="UART", data_type="uint8_t", fields=["status"]),
    ]


@pytest.mark.parametrize("name,expected", [
    ("CAN_Speed", "CAN"), ("canSpeed", "CAN"), ("CANSpeed", "CAN"),
    ("UartStatus", "UART"), ("jtag_status", "JTAG"), ("READ_JTAG", "JTAG"),
    ("internal_status", "INTERNAL"), ("calculate_average", "UNKNOWN"),
    ("scan_value", "UNKNOWN"), ("candidate_count", "UNKNOWN"),
    ("can_uart", "UNKNOWN"), ("CANDIDATE", "UNKNOWN"),
])
def test_rename(name: str, expected: str) -> None:
    text = f"void {name}(int uart) {{}}"
    record, = parse_sources([Source(filename="renamed.c", text=text)])
    assert (record.name, record.protocol) == (name, expected)


def test_ignore_nondefinitions() -> None:
    text = """// void fake() {}
/* void hidden() {} */
#define ACTION(x) run(x)
void prototype(int x);
void real(void) { run(1); }
"""
    record, = parse_sources([Source(filename="stub.h", text=text)])
    assert (record.name, record.line) == ("real", 5)
    assert record.fields == [] and record.data_type is None


def test_empty() -> None:
    assert parse_sources([]) == []
    assert parse_sources([Source(filename="blank.c", text=" \n")]) == []
    with pytest.raises(ValidationError):
        Source(filename="blank.c", text="")
    # Exercise the defensive guard even if an upstream caller bypasses validation.
    assert parse_sources([Source.model_construct(filename="blank.c", text="")]) == []


@pytest.mark.parametrize("text", ["void broken(int x { }", "void incomplete() {", "???"])
def test_malformed(text: str) -> None:
    assert parse_sources([Source(filename="bad.c", text=text)]) == []


def test_multiple_sources() -> None:
    a = Source(filename="a.c", text="\nvoid same() {}\nvoid next() {}")
    b = Source(filename="b.c", text="void same() {}")
    first = parse_sources([b, a])
    assert first == parse_sources([b, a]) == parse_sources([a, b])
    assert [(f.id, f.filename, f.line, f.name) for f in first] == [
        ("F1", "a.c", 2, "same"), ("F2", "a.c", 3, "next"),
        ("F3", "b.c", 1, "same"),
    ]


def test_cpp() -> None:
    text = "namespace Demo {\nint readCan(const int& count) { return count; }\n}"
    record, = parse_sources([Source(filename="demo.cpp", text=text)])
    assert (record.name, record.line, record.protocol) == ("readCan", 2, "CAN")
    assert (record.data_type, record.fields) == ("int", ["count"])


@pytest.mark.parametrize("params,kind,fields", [
    ("", None, []), ("int x, int y", "int", ["x", "y"]),
    ("int x, float y", None, ["x", "y"]), ("int *value", "int", ["value"]),
])
def test_parameters(params: str, kind: str | None, fields: list[str]) -> None:
    text = f"void sample({params}) {{}}"
    record, = parse_sources([Source(filename="params.c", text=text)])
    assert (record.data_type, record.fields) == (kind, fields)
