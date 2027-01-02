"""Technical OCR decision tests plus two real, reproducibly rendered regressions."""
import numpy as np
import pytest

from t2 import adapter, technical_ocr as tech, vision
from t2.research.generator import make


def word(text, x=10, confidence=95, y=20):
    return dict(text=text, bbox=(x, y, 40, 20), conf=confidence)


def test_supported_types_and_identifiers():
    kinds = [f"{prefix}{width}_t" for prefix in ("int", "uint") for width in (8, 16, 32, 64)]
    for kind in kinds + "float double bool char int size_t intptr_t uintptr_t rotor_t interval_t".split():
        assert vision._parse_type_and_fields_line(kind + " motorSpeed value_2 phose") == (
            kind, ["motorSpeed", "value_2", "phose"], False)


def test_uncorroborated_width_never_becomes_typedef():
    for damaged in "int6_t uintl6_t uinti6_t uint8t uint8&_t int&_t uintI6_t".split():
        assert not vision._is_clean_c_type_token(damaged)
        assert vision._parse_type_and_fields_line(damaged + " rpm") == (None, ["rpm"], True)


def test_agreement_requires_two_regions_and_no_conflict():
    a = tech.Reading("int8_t", 88, "word")
    b = tech.Reading("int8_t", 68, "line")
    assert tech.agree([a, b]) == b
    assert tech.agree([a, a]) is None
    assert tech.agree([a, b, tech.Reading("int16_t", 70, "word")]) is None
    for invalid in (float("nan"), float("inf"), -1, 101, 20):
        assert tech.agree([a, tech.Reading("int8_t", invalid, "line")]) is None


def test_underscore_seam_needs_close_aligned_boxes():
    def tokens(last):
        out, _ = vision.reconstruct_line_tokens([word("int"), word("sensor", 60), last])
        return [w["text"] for w in out]
    assert tokens(word("_id", 102)) == ["int", "sensor_id"]
    assert tokens(word("_id", 114)) == ["int", "sensor", "_id"]
    assert tokens(word("_id", 102, y=45)) == ["int", "sensor", "_id"]
    assert tokens(word("rpm", 102)) == ["int", "sensor", "rpm"]


def test_split_width_and_suffix():
    for a, b in [("uint16", "_t"), ("uint", "16_t"), ("uint16_", "t")]:
        out, _ = vision.reconstruct_line_tokens([word(a), word(b, 52)])
        assert [w["text"] for w in out] == ["uint16_t"]


def test_disagreement_does_not_copy_label(monkeypatch):
    def read(self, image, words, scale, region):
        if region == "line":
            return [tech.Reading("int8_t", 90, region), tech.Reading("tune", 94, region)]
        return [tech.Reading("tone", 96, region)]
    monkeypatch.setattr(tech.Budget, "read", read)
    warnings = []
    raw = [word("int8_t"), word("tone", 75)]
    result = tech.verify(None, raw, "CAN Tune", tech.Budget(), warnings)
    assert result == raw[:1] and len(warnings) == 1 and "withheld" in warnings[0]
    assert raw[1]["text"] == "tone"


def test_retry_budget_and_timeout(monkeypatch):
    calls = []

    def timeout(*args, **kw):
        calls.append(kw["timeout"])
        raise RuntimeError("timeout")

    monkeypatch.setattr(tech.pytesseract, "image_to_data", timeout)
    budget = tech.Budget(2)
    image = np.arange(10000, dtype=np.uint8).reshape(100, 100)
    for _ in range(3):
        raw = [word("int6_t"), word("rpm", 55)]
        assert tech.verify(image, raw, "UART Load", budget, []) == raw
    assert calls == [3, 3]


def test_clean_unrelated_identifier_needs_no_retry():
    words = [word("uint16_t"), word("phose", 70)]
    budget = tech.Budget()
    assert tech.verify(None, words, "CAN Orbit", budget, []) == words
    assert budget.remaining == 12


def test_missing_metadata_warnings_include_final_id():
    edge = dict(source_id="C2", target_id="C1", bbox=dict(x=0, y=100, width=300, height=20))
    parsed = vision.parse_interface_text([edge], [word("UART")])
    components = [dict(x=x, y=0, width=80, height=100, lines=[dict(text=i)])
                  for x, i in zip((0, 300), ("C1", "C2"))]
    obj = vision.assemble_architecture(components, dict(warnings=[]), parsed)
    assert len(obj.warnings) == len(set(obj.warnings)) == 2
    assert all(w.startswith("I1:") for w in obj.warnings)


@pytest.mark.parametrize("index,kind,field", [(6, "uint16_t", "phase"), (15, "int8_t", "mode")])
def test_degraded_metadata_real_ocr(index, kind, field):
    _, ext, data = make(3, index)
    a = adapter.extract("unrelated." + ext, data)
    assert a == adapter.extract("other." + ext, data)
    edge, = a.interfaces
    assert (edge.data_type, edge.fields) == (kind, [field])
    assert 0 < edge.confidence < 1 and not a.warnings
