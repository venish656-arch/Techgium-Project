"""Real OCR release gate and semantic regressions. Run geometry independently via test_vision."""
from pathlib import Path

import cv2
import numpy as np
import pytest
import pytesseract

from shared.models import Architecture, check_plan, check_results
from shared.samples import sources
from t2 import adapter, vision
from t2.ocr_probe import resolve_tesseract_cmd


@pytest.fixture(scope="module")
def english_ocr():
    cmd = resolve_tesseract_cmd()
    assert cmd, "Release checks require local Tesseract 5 on PATH"
    pytesseract.pytesseract.tesseract_cmd = cmd
    assert str(pytesseract.get_tesseract_version()).startswith("5.")
    assert "eng" in pytesseract.get_languages(), "Install English trained data"


@pytest.mark.parametrize("suffix", ["png", "pdf"])
def test_reference_pipeline(english_ocr, suffix):
    from t3.adapter import analyze
    from t4.adapter import validate

    fixtures = Path(__file__).resolve().parents[1] / "fixtures"
    raw = (fixtures / f"demo.{suffix}").read_bytes()
    actual = adapter.extract(f"unrelated.{suffix}", raw)
    assert isinstance(actual, Architecture)
    expected = Architecture.model_validate_json((fixtures / "architecture.json").read_bytes())
    assert actual.components == expected.components
    assert len(actual.interfaces) == len(expected.interfaces)
    for got, want in zip(actual.interfaces, expected.interfaces, strict=True):
        assert got.model_dump(exclude={"confidence"}) == want.model_dump(exclude={"confidence"})
        assert got.confidence is None or 0 <= got.confidence <= 1

    src = sources()
    plan = check_plan(actual, src, analyze(actual, src))
    functions = {f.id: f.name for f in plan.functions}
    assert [(m.interface_id, m.status, functions[m.function_id]) for m in plan.mappings] == [
        ("I1", "matched", "can_speed"), ("I2", "matched", "uart_status")
    ]
    assert len(plan.threats) == 8 and len(plan.cases) == 6
    results = check_results(plan, validate(plan))
    assert len(results.results) == 6
    assert all(r.status == "PASS" for r in results.results)


@pytest.mark.parametrize("kind", [
    "uint8_t", "uint16_t", "uint32_t", "int8_t", "int16_t", "int32_t", "float", "double", "bool"
])
def test_clean_metadata(kind):
    assert vision._parse_type_and_fields_line(f"  {kind}  left right  ") == (
        kind, ["left", "right"], False
    )


def test_no_guesses():
    for text in ("uintl6_t", "uinti6_t"):
        assert vision._parse_type_and_fields_line(text + " value") == (None, ["value"], True)
    assert vision._parse_type_and_fields_line("") is None


def test_component_crops(english_ocr):
    for label in ("Gateway ECU", "Sensor ECU", "Debug Console", "Data Logger",
                  "Power Controller", "Vehicle Monitor", "CAN Gateway", "Control Unit 2",
                  "Relay", "ECU"):
        canvas = np.full((200, 500, 3), 255, np.uint8)
        cv2.rectangle(canvas, (20, 20), (480, 180), (0, 0, 0), 3)
        cv2.putText(canvas, label, (65, 110), cv2.FONT_HERSHEY_SIMPLEX, 1,
                    (0, 0, 0), 2, cv2.LINE_AA)
        crop = vision._component_reading(canvas, vision.detect_rectangles(canvas)[0])
        assert crop[0] == label


@pytest.mark.parametrize("name,metadata,protocol,kind", [
    ("UART Load", "uint32_t load", "UART", "uint32_t"),
    ("Load", "uint32_t load", "UNKNOWN", "uint32_t"),
    ("UART Load", "", "UART", None),
])
def test_changed_layout(english_ocr, name, metadata, protocol, kind):
    image = np.full((360, 1100, 3), 255, np.uint8)
    for x, label in [(40, "Power Controller"), (780, "Relay")]:
        cv2.rectangle(image, (x, 80), (x + 280, 260), (0, 0, 0), 3)
        cv2.putText(image, label, (x + 25, 180), 0, .8, (0, 0, 0), 2, cv2.LINE_AA)
    cv2.arrowedLine(image, (774, 170), (326, 170), (0, 0, 0), 2, tipLength=.06)
    for y, text in [(135, name), (220, metadata)]:
        cv2.putText(image, text, (450, y), 0, .85, (0, 0, 0), 2, cv2.LINE_AA)
    arch = adapter.extract("alternate.png", cv2.imencode(".png", image)[1].tobytes())
    assert [c.name for c in arch.components] == ["Power Controller", "Relay"]
    link, = arch.interfaces
    assert (link.source_id, link.target_id) == ("C2", "C1")
    assert (link.name, link.protocol, link.data_type) == (name, protocol, kind)
    assert link.fields == (["load"] if metadata else [])


def test_width_requires_agreement():
    assert vision._agree_width("l6", [("16", 90), ("32", 91)]) is None
    assert vision._agree_width("i6", [("16", 95), ("16", 15)]) is None
    assert vision._agree_width("i6", [("32", 95), ("32", 90)]) is None


def test_conflicting_crop_keeps_unknown_and_warns(monkeypatch):
    readings = iter([("16", 96), ("32", 95)])
    monkeypatch.setattr(vision, "_width_crop", lambda *args: np.zeros((25, 30), np.uint8))
    monkeypatch.setattr(vision, "_read_line", lambda *args, **kwargs: next(readings))
    edge = {"source_id": "C2", "target_id": "C1",
            "bbox": {"x": 50, "y": 100, "width": 300, "height": 20}}
    tokens = [
        {"text": "UART", "conf": 90, "bbox": (90, 60, 50, 20)},
        {"text": "uinti6_t", "conf": 60, "bbox": (90, 135, 90, 20)},
        {"text": "load", "conf": 96, "bbox": (190, 135, 50, 20)},
    ]
    link, = vision.parse_interface_text([edge], tokens, image=np.zeros((200, 400), np.uint8))
    assert link["data_type"] is None and link["fields"] == ["load"]
    assert any("data type" in warning for warning in link["warnings"])


def test_spacing_requires_evidence(monkeypatch):
    # An uncertain alternative must not change an acronym, punctuation or digit.
    component = {"lines": [{"text": "CANbus-2", "words": [{"conf": 78}]}]}
    monkeypatch.setattr(vision, "_component_reading", lambda *_: ("CAN bus-3", 95))
    warnings = []
    vision._review_labels(np.zeros((80, 200), np.uint8), [component], warnings)
    assert component["lines"][0]["text"] == "CANbus-2"
    assert warnings
