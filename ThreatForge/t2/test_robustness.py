"""Controlled development diagrams. Expected semantics come from drawing inputs."""
import cv2
import numpy as np
import pytest

from t2 import vision as v
from t2.ocr_probe import parse_confidence


def drawing(gap=360, stroke=2, reverse=False, names=("Data Logger", "CAN Gateway"),
            kind="uint16_t", width=248, font=.78):
    a = np.full((340, 80 + 2 * width + gap, 3), 255, np.uint8)

    def label(s, x, y):
        w = cv2.getTextSize(s, 0, font, 2)[0][0]
        cv2.putText(a, s, (x - w // 2, y), 0, font, 0, 2, cv2.LINE_AA)

    for j, name in enumerate(names):
        x = 40 + j * (width + gap)
        cv2.rectangle(a, (x, 90), (x + width, 250), 0, 3)
        label(name, x + width // 2, 178)
    start, end = 40 + width + 6, 40 + width + gap - 6
    if reverse:
        start, end = end, start
    cv2.arrowedLine(a, (start, 170), (end, 170), 0, stroke, tipLength=.06)
    label("CAN Flow", a.shape[1] // 2, 135)
    label(kind + " flow", a.shape[1] // 2, 217)
    return a


def test_percentages():
    for bad in (-1, -4, 110, float("nan"), float("inf"), -float("inf"), "", None, "x"):
        assert parse_confidence(bad) is None
        assert v._normalize_ocr_confidence([{"conf": bad}]) is None
    for raw in (0, 1, 50, 80, 100):
        assert v._normalize_ocr_confidence([{"conf": raw}]) == raw / 100
    assert v._normalize_ocr_confidence([{"conf": 110}, {"conf": 50}]) == .5
    assert v._conservative_pair_conf(110, None) is None


@pytest.mark.parametrize("margin,thickness", [(0, 1), (7, 6), (26, 2)])
def test_page_frame(margin, thickness):
    a = drawing()
    cv2.rectangle(a, (margin, margin), (a.shape[1]-1-margin, 339-margin), 0, thickness)
    boxes = v.detect_rectangles(a)
    assert len(boxes) == 2
    assert v.detect_arrows(a, boxes)["connections"][0]["direction"] == "right"


def test_decoration_and_disconnected():
    a = drawing()
    cv2.rectangle(a, (320, 20), (420, 70), 0, 2)
    cv2.rectangle(a, (3, 10), (230, 75), 0, 2)
    cv2.putText(a, "Monitor", (20, 50), 0, .8, 0, 2)
    arch = v.extract_diagram_architecture(a, [])
    assert len(arch.components) == 3 and len(arch.interfaces) == 1
    assert arch.warnings


@pytest.mark.parametrize("gap,stroke,reverse", [(190, 1, True), (410, 4, False), (500, 3, True)])
def test_spacing(gap, stroke, reverse):
    a = drawing(gap, stroke, reverse)
    boxes = v.detect_rectangles(a)
    assert v.detect_arrows(a, boxes)["connections"][0]["direction"] == ("left" if reverse else "right")
    a[:, 292:284+gap] = 255
    assert not v.detect_arrows(a, boxes)["connections"]


@pytest.mark.parametrize("turns", [0, 1, 2, 3])
def test_page_rotation(turns):
    a = np.ascontiguousarray(np.rot90(drawing(), turns))
    arch = v.extract_diagram_architecture(a)
    assert [c.name for c in arch.components] == ["Data Logger", "CAN Gateway"]
    edge, = arch.interfaces
    assert (edge.source_id, edge.target_id, edge.protocol, edge.data_type, edge.fields) == (
        "C1", "C2", "CAN", "uint16_t", ["flow"])


def test_half_scale():
    a = cv2.resize(drawing(), None, fx=.5, fy=.5)
    arch = v.extract_diagram_architecture(a)
    assert [c.name for c in arch.components] == ["Data Logger", "CAN Gateway"]
    edge, = arch.interfaces
    assert edge.data_type == "uint16_t" and edge.fields == ["flow"]


def test_large_edge_box_and_inner_stroke():
    a = np.full((400, 700, 3), 255, np.uint8)
    cv2.rectangle(a, (1, 5), (670, 375), 0, 5)
    assert len(v.detect_rectangles(a)) == 1


def test_crop_only_and_invalid_retry(monkeypatch):
    box = {"lines": []}
    monkeypatch.setattr(v, "_component_reading", lambda *_: ("Control Unit 2", 94))
    warnings = []
    v._review_labels(None, [box], warnings)
    assert box["lines"][0]["text"] == "Control Unit 2" and warnings
    monkeypatch.setattr(v.pytesseract, "image_to_data", lambda *a, **kw: {"text": ["42"], "conf": [110]})
    assert v._read_line(np.zeros((20, 20), np.uint8))[1] == 0


def test_touching_left_head():
    a = drawing(reverse=True, width=304, gap=416)
    small = cv2.resize(a, None, fx=.5, fy=.5)
    link, = v.extract_diagram_architecture(small).interfaces
    assert (link.source_id, link.target_id) == ("C2", "C1")


def test_label_conflict_preserves_suffix(monkeypatch):
    line = {"text": "Valve Nodes", "words": [{"conf": 45}]}
    box = dict(x=0, y=0, width=200, height=80, lines=[line])
    monkeypatch.setattr(v, "_component_reading", lambda *_: ("Valve Node", 96))
    monkeypatch.setattr(v, "_read_line", lambda *a, **kw: ("Valve Nodes", 95))
    warnings = []
    v._review_labels(np.zeros((80, 200), np.uint8), [box], warnings)
    assert line["text"] == "Valve Nodes" and warnings
