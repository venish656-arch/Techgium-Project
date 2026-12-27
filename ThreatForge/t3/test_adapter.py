"""Public T3 integration checks using only fictional in-memory data."""

import inspect
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from shared.models import Architecture, Interface, Plan, Source, check_plan
from shared.samples import sample, sources
from t3 import adapter
from t3.adapter import analyze


def cabin_example():
    """Manual labels for a fictional cabin display, independent of matcher output."""
    reference = {"Temp": "canCabinTemperature", "Lamp": "panel_light",
                 "Fan": "uartFanLevel", "Clock": None}

    def link(key, name, protocol, dtype, field):
        return Interface(id=key, name=name, protocol=protocol, data_type=dtype,
                         fields=[field], source_id="Controls", target_id="Display",
                         confidence=None)

    design = Architecture(
        version="1.0", warnings=[],
        components=[dict(id="Controls", name="Cabin Controls"),
                    dict(id="Display", name="Comfort Display")],
        interfaces=[
            link("Temp", "CAN Cabin Temperature", "CAN", "float", "degrees"),
            link("Lamp", "Panel brightness", "UNKNOWN", "int", "brightness"),
            link("Fan", "UART_Fan_Level", "UART", "unsigned", "level"),
            link("Clock", "Internal clock", "INTERNAL", "long", "ticks"),
        ])
    files = [
        Source(filename="panel.cpp", text="void panel_light(int brightness) {}\n"
               "void repaint_logo(bool visible) {}"),
        Source(filename="climate.c", text="void canCabinTemperature(float degrees) {}\n"
               "void uartFanLevel(unsigned level) {}"),
    ]
    return design, files, reference


def associations(plan):
    names = {f.id: f.name for f in plan.functions}
    return {m.interface_id: names[m.function_id] if m.function_id else None
            for m in plan.mappings}


def counts(reference, actual):
    assert actual.keys() == reference.keys()
    linked = sum(actual[k] == v for k, v in reference.items() if v is not None)
    absent = sum(actual[k] is None for k, v in reference.items() if v is None)
    return linked, absent, len(reference) - linked - absent


def test_implemented_mode():
    assert adapter.MODE == "implemented"


def test_public_contract_and_demo():
    assert list(inspect.signature(analyze).parameters) == ["architecture", "sources"]
    assert analyze.__annotations__ == {
        "architecture": Architecture, "sources": list[Source], "return": Plan}
    a, files = sample(Architecture), sources()
    p = analyze(a, files)
    assert isinstance(p, Plan) and p.version == "1.0"
    assert check_plan(a, files, p) == p
    assert len(p.functions) == len(p.mappings) == 2
    assert {f.name: (f.filename, f.line, f.protocol, f.data_type, tuple(f.fields))
            for f in p.functions} == {
        "can_speed": ("demo.c", 3, "CAN", "uint16_t", ("speed",)),
        "uart_status": ("demo.c", 4, "UART", "uint8_t", ("status",))}
    assert associations(p) == {"I1": "can_speed", "I2": "uart_status"}
    assert all(m.status == "matched" and m.score == 1 for m in p.mappings)
    assert any("Synthetic" in w for w in p.warnings)


def test_demo_traceability():
    p = analyze(sample(Architecture), sources())
    reviews = {t.id: t for t in p.threats}
    assert len(reviews) == len(p.threats) == 8
    assert {t.stride for t in p.threats} == set("STRIDE")
    assert all(t.risk == t.likelihood * t.impact for t in p.threats)
    assert {t.interface_id for t in p.threats} == {"I1", "I2"}
    assert len({c.id for c in p.cases}) == len(p.cases) == 6
    assert {c.kind: (reviews[c.threat_id].interface_id, reviews[c.threat_id].stride,
                     c.expected) for c in p.cases} == {
        "AUTHORIZATION": ("I1", "S", "REJECT"), "FRESHNESS": ("I1", "S", "REJECT"),
        "LENGTH": ("I1", "D", "REJECT"), "INTEGRITY": ("I1", "T", "REJECT"),
        "INPUT_RANGE": ("I1", "T", "REJECT"), "DEBUG_LOCK": ("I2", "I", "LOCKED")}
    untested = reviews.keys() - {c.threat_id for c in p.cases}
    assert len(untested) == 2
    assert {reviews[k].stride for k in untested} == {"R", "E"}
    assert all(set(c.model_dump()) == {"id", "threat_id", "kind", "expected"} for c in p.cases)
    assert "results" not in p.model_dump()


def test_cabin():
    a, files, reference = cabin_example()
    p = analyze(a, files)
    assert check_plan(a, files, p) == p
    assert len(p.functions) == len(p.mappings) == 4
    assert not p.threats and not p.cases
    assert "repaint_logo" not in associations(p).values()
    assert counts(reference, associations(p)) == (3, 1, 0)
    rows = {m.interface_id: m for m in p.mappings}
    assert rows["Clock"].score is None and rows["Clock"].function_id is None
    assert rows["Clock"].status == "unmatched"
    assert rows["Lamp"].status == "review" and .5 <= rows["Lamp"].score < .75
    assert any("Lamp: provisional" in w for w in p.warnings)
    assert any("Clock: unmatched" in w for w in p.warnings)
    assert sum("no demonstration policy" in w for w in p.warnings) == 4


def test_counts_separate_mistakes():
    assert counts({"A": "x", "B": None, "C": "y"}, {"A": "x", "B": "y", "C": None}) == (1, 0, 2)


@pytest.mark.parametrize("files", [[], [Source(filename="stub.c", text="void hidden(void);")]])
def test_no_definitions(files):
    p = analyze(sample(Architecture), files)
    assert not p.functions and len(p.mappings) == 2
    assert all(m.status == "unmatched" and m.function_id is None and m.score is None
               for m in p.mappings)
    assert len(p.threats) == 8
    assert any("No supported" in w for w in p.warnings)
    assert "hidden" not in str(p.warnings)


def test_empty_interfaces():
    a = sample(Architecture)
    a.interfaces = []
    p = analyze(a, sources())
    assert len(p.functions) == 2
    assert not (p.mappings or p.threats or p.cases or p.warnings)


def test_renamed_function():
    files = sources()
    files[0].text = files[0].text.replace("can_speed", "can_vehicle_speed")
    p = analyze(sample(Architecture), files)
    assert associations(p)["I1"] == "can_vehicle_speed"
    assert next(m.score for m in p.mappings if m.interface_id == "I1") < 1


def test_label_and_metadata():
    a = sample(Architecture)
    i = next(i for i in a.interfaces if i.id == "I1")
    i.name = "CAN Vehicle Speed"
    p = analyze(a, sources())
    assert next(m.score for m in p.mappings if m.interface_id == i.id) < 1
    i.data_type, i.fields, i.protocol = None, [], "UNKNOWN"
    changed = analyze(a, sources())
    assert associations(changed)["I1"] is None
    assert all(t.interface_id == "I2" for t in changed.threats)
    assert "I1: no demonstration policy applies." in changed.warnings


def test_remove_and_add():
    a = sample(Architecture)
    files = sources()
    files[0].text = "\n".join(line for line in files[0].text.splitlines() if "uart_status" not in line)
    assert associations(analyze(a, files)) == {"I1": "can_speed", "I2": None}
    extra = Source(filename="a.c", text="void decorate(void) {}")
    p = analyze(a, [extra, *sources()])
    assert len(p.functions) == 3
    assert associations(p) == {"I1": "can_speed", "I2": "uart_status"}


def test_duplicate_labels_and_functions():
    a = sample(Architecture)
    a.interfaces = [a.interfaces[0].model_copy(update={"id": key}) for key in ("A", "B")]
    files = [Source(filename=f, text="void can_speed(uint16_t speed) {}") for f in ("x.c", "y.c")]
    p = analyze(a, files)
    assert {m.interface_id for m in p.mappings} == {"A", "B"}
    assert {m.function_id for m in p.mappings} == {f.id for f in p.functions} == {"F1", "F2"}


def test_isolation_and_order():
    a, files, _ = cabin_example()
    a.warnings = ["Unclear label", "Unclear label"]
    original = deepcopy((a, files))
    first = analyze(a, files)
    assert first.warnings.count("Unclear label") == 1
    assert len(first.warnings) == len(set(first.warnings))
    assert first == analyze(a, files)
    assert (a, files) == original
    assert first == analyze(a, files[::-1])
    a.interfaces.reverse()
    assert first == analyze(a, files)
    other = analyze(sample(Architecture), sources())
    assert other != first and "Unclear label" not in other.warnings
    assert analyze(*original) == first


def test_no_fixture_or_t4_dependency():
    a, files, _ = cabin_example()
    with patch.object(Path, "read_bytes", side_effect=AssertionError), \
         patch.object(Path, "read_text", side_effect=AssertionError):
        assert analyze(a, files).functions
    code = inspect.getsource(adapter)
    assert "shared.samples" not in code and "import t4" not in code and "from t4" not in code


def test_validation_propagates():
    a = sample(Architecture)
    with patch.object(adapter, "check_plan", side_effect=ValueError("invalid plan")):
        with pytest.raises(ValueError, match="invalid plan"):
            analyze(a, sources())
    a.interfaces[0].target_id = "Missing"
    with pytest.raises(ValidationError):
        analyze(a, sources())
