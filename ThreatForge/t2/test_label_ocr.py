"""Spatial label recovery and independent declaration evidence."""
import numpy as np
import pytest

from t2 import adapter, vision as v, technical_ocr as tech
from t2.research.generator import make


def word(text, x, y=20, w=42, h=20, conf=94):
    return dict(text=text, bbox=(x, y, w, h), conf=conf)


def test_dupe_only_at_same_position():
    first = word("Bus", 10)
    lines = v.associate_component_labels([dict(x=0, y=0, width=180, height=100)],
                                         [first, word("Bus", 11), word("Bus", 70)])[0]["lines"]
    assert lines[0]["text"] == "Bus Bus"


def test_split_primitive_width():
    result, _ = v.reconstruct_line_tokens([word("int", 10), word("8_t", 56), word("x", 110)])
    assert [w["text"] for w in result] == ["int8_t", "x"]


def test_multiline_neighbours():
    boxes = [dict(x=x, y=0, width=160, height=160) for x in [0, 250]]
    words = [word("Module", 8, 100), word("CAN", 180), word("ECU", 260),
             word("Monitoring", 8, 60), word("Vehicle", 8)]
    got = v.associate_component_labels(boxes, words)
    assert [[line["text"] for line in c["lines"]] for c in got] == [
        ["Vehicle", "Monitoring", "Module"], ["ECU"]]


def test_real_multiline_and_repeat():
    def extract(g, i):
        _, ext, data = make(g, i)
        return adapter.extract("input." + ext, data)
    first = extract(7, 12)
    assert [c.name for c in first.components] == ["Thermal Switch", "Climate Bridge"]
    assert extract(2, 2).components[-1].name == "Logic Switch"
    assert first == extract(7, 12)



def test_interior_keeps_near_edge_ink_and_excludes_neighbor():
    from t2.label_ocr import interior
    image = np.zeros((120, 240), np.uint8)
    image[4:116, 4:116] = 255
    image[20:45, 9:14] = 77
    crop = interior(image, dict(x=0, y=0, width=120, height=120))
    assert 77 in crop and 0 not in crop and crop.shape == (108, 108)


def test_only_remove_overlapping_artifact_with_crop_support():
    from t2.label_ocr import resolve
    box = dict(x=0, y=0, width=140, height=80)
    line = dict(text="Unit .", words=[word("Unit", 8), word(".", 25, w=4, h=4, conf=20)])
    box["lines"] = [line]
    image = np.zeros((80, 140), np.uint8)
    _, warning = resolve(image, box, lambda *a, **kw: ("Unit A", 95), 2)
    assert warning and line["text"] == "Unit ."
    _, warning = resolve(image, box, lambda *a, **kw: ("Unit", 95), 2)
    assert warning == "" and line["text"] == "Unit"


def test_meaningful_symbols_and_uncommon_names_are_preserved():
    from t2.label_ocr import resolve
    for label in ("LogicX", "Logie", "ECU_01", "Controller-2", "Filter A/B", "V2.0",
                  "Unit (Left)", "Unit #2", "CAN-FD Controller", "Sensor (A)", "I/O Interface"):
        line = dict(text=label, words=[word(label, 12)])
        assert resolve(None, {"lines": [line]}, None, 2) == (2, None)
        assert line["text"] == label


def test_weak_uncommon_spelling_requires_consensus():
    from t2.label_ocr import resolve
    box = dict(x=0, y=0, width=140, height=80,
               lines=[dict(text="Logie", words=[word("Logie", 12, conf=76)])])
    answers = iter([("Logic", 95), ("Logie", 95)])
    remaining, _ = resolve(np.ones((80, 140), np.uint8), box,
                           lambda *a, **kw: next(answers), 2)
    assert remaining == 0 and box["lines"][0]["text"] == "Logie"


def test_interface_symbol_needs_line_and_word_agreement(monkeypatch):
    raw = [word("UART", 10), word("Signa!", 60, conf=70)]
    def recognize(self, image, words, scale, region):
        if region == "line":
            return [tech.Reading("UART", 91, region), tech.Reading("Signal", 92, region)]
        return [tech.Reading("Signal" if image else "Signa!", 94, region)]
    monkeypatch.setattr(tech.Budget, "read", recognize)
    warnings = []
    assert tech.verify_name(True, raw, tech.Budget(), warnings)[1]["text"] == "Signal"
    assert not warnings
    assert tech.verify_name(False, raw, tech.Budget(), warnings) == raw
    assert "interface name" in warnings[0]


def test_separated_suffix_requires_alignment_and_crop_evidence(monkeypatch):
    words = [word("int16", 10, conf=48), word("_t", 60), word("sensor_id", 120)]
    def recognize(self, image, words, scale, region):
        return [tech.Reading(w["text"], 90, region) for w in words]
    monkeypatch.setattr(tech.Budget, "read", recognize)
    result = tech.confirm_fragments(None, words, tech.Budget())
    merged, _ = v.reconstruct_line_tokens(result)
    assert [w["text"] for w in merged] == ["int16_t", "sensor_id"]
    words[1]["bbox"] = (95, 50, 22, 20)
    assert tech.confirm_fragments(None, words, tech.Budget()) == words


def test_multiple_fields_keep_order_case_and_valid_partial_tokens():
    for declaration, expected in [("int8_t x y", ["x", "y"]),
                                  ("rotor_t controlFlag reading_2 flux", ["controlFlag", "reading_2", "flux"]),
                                  ("float offset ? sensor_id", ["offset", "sensor_id"]),
                                  ("uint32_t", [])]:
        assert v._parse_type_and_fields_line(declaration)[1] == expected


def test_placeholder_needs_image_support_for_field_role(monkeypatch):
    words = [word("222", 10), word("phose", 60)]
    def recognize(self, image, words, scale, region):
        return [tech.Reading(image, 80, region), tech.Reading("phose", 90, region)]
    monkeypatch.setattr(tech.Budget, "read", recognize)
    assert tech.unknown_fields("22?", words, tech.Budget()) == ["phose"]
    assert tech.unknown_fields("222", words, tech.Budget()) == []
    assert tech.unknown_fields("22?", [word("note", 10), words[1]], tech.Budget()) == []


def test_confidence_when_only_type_is_visible():
    edge = dict(source_id="C1", target_id="C2", bbox=dict(x=0, y=80, width=240, height=20))
    words = [word("CAN", 12, y=40), word("int32_t", 12, y=124, conf=64)]
    parsed, = v.parse_interface_text([edge], words, image=np.zeros((180, 260), np.uint8))
    assert parsed["confidence"] == .64 and not parsed["fields"]
    assert any("field" in w for w in parsed["warnings"])
    for value in (float("inf"), float("nan"), -1, 105):
        assert v._normalize_ocr_confidence([dict(conf=value)]) is None
