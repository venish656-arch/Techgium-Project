"""Tests for Milestone 2 OpenCV rectangle detection and label association in t2/vision.py."""
from __future__ import annotations

from pathlib import Path

import cv2
import fitz
import numpy as np
import pytesseract
import pytest

from pydantic import ValidationError

from shared.models import Architecture
from t2.ocr_probe import decode_image_bytes, extract_ocr_words, resolve_tesseract_cmd
from t2.vision import (
    assemble_architecture,
    associate_component_labels,
    detect_arrows,
    detect_rectangles,
    extract_connector_ocr_words,
    extract_diagram_architecture,
    extract_pdf_architecture,
    parse_interface_text,
    preprocess_connector_crop,
    reconstruct_line_tokens,
    render_pdf_page,
)

FIXTURE_DEMO = Path(__file__).resolve().parent.parent / "fixtures" / "demo.png"
FIXTURE_DEMO_PDF = Path(__file__).resolve().parent.parent / "fixtures" / "demo.pdf"


def test_detect_rectangles_on_demo_png() -> None:
    """Detect the three component boxes in fixtures/demo.png left-to-right."""
    image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    boxes = detect_rectangles(image)

    assert len(boxes) == 3
    expected = [
        (48, 138, 384, 174),
        (908, 138, 384, 174),
        (1768, 138, 384, 174),
    ]
    for box, (ex, ey, ew, eh) in zip(boxes, expected):
        assert set(box.keys()) == {"x", "y", "width", "height"}
        assert abs(box["x"] - ex) <= 4
        assert abs(box["y"] - ey) <= 4
        assert abs(box["width"] - ew) <= 4
        assert abs(box["height"] - eh) <= 4

    assert [b["x"] for b in boxes] == sorted(b["x"] for b in boxes)


def test_detect_rectangles_on_synthetic_image() -> None:
    """Detect three boxes in a synthetic image while ignoring noise and full-frame border."""
    canvas = np.full((500, 1200, 3), 255, dtype=np.uint8)

    # Full-canvas border should be excluded.
    cv2.rectangle(canvas, (2, 2), (1197, 497), (0, 0, 0), thickness=3)

    # Three component boxes with thick borders (producing inner and outer contours)
    # placed out of order in drawing sequence to verify deterministic left-to-right sort.
    cv2.rectangle(canvas, (820, 150), (1080, 310), (0, 0, 0), thickness=4)
    cv2.rectangle(canvas, (80, 140), (320, 290), (0, 0, 0), thickness=4)
    cv2.rectangle(canvas, (450, 190), (700, 340), (0, 0, 0), thickness=4)

    # Small box below minimum 60x40 threshold should be ignored.
    cv2.rectangle(canvas, (350, 40), (390, 70), (0, 0, 0), thickness=2)

    ok, encoded = cv2.imencode(".png", canvas)
    assert ok
    decoded = decode_image_bytes(encoded.tobytes())

    boxes = detect_rectangles(decoded)
    assert len(boxes) == 3

    expected = [
        (80, 140, 241, 151),
        (450, 190, 251, 151),
        (820, 150, 261, 161),
    ]
    for box, (ex, ey, ew, eh) in zip(boxes, expected):
        assert abs(box["x"] - ex) <= 4
        assert abs(box["y"] - ey) <= 4
        assert abs(box["width"] - ew) <= 4
        assert abs(box["height"] - eh) <= 4


def test_associate_component_labels_on_demo_png() -> None:
    """Associate OCR labels with the three component boxes in fixtures/demo.png."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    rectangles = detect_rectangles(image)
    words = extract_ocr_words(image)

    labeled = associate_component_labels(rectangles, words)
    assert len(labeled) == 3

    for comp in labeled:
        assert len(comp["lines"]) >= 1
        for line in comp["lines"]:
            for word in line["words"]:
                assert isinstance(word["conf"], float)
                assert len(word["bbox"]) == 4

    joined_texts = [" ".join(line["text"] for line in comp["lines"]) for comp in labeled]
    assert joined_texts[0] == "Sensor ECU"
    assert "Gateway" in joined_texts[1] and "ECU" in joined_texts[1]
    assert joined_texts[2] == "Debug Console"

    # Connector words outside component rectangles must not leak into component labels.
    all_component_text = " ".join(joined_texts)
    for external_token in ("CAN", "UART", "Status", "uint8_t"):
        assert external_token not in all_component_text


def test_associate_component_labels_excludes_outside_text() -> None:
    """Words whose centers lie outside rectangles must not be assigned."""
    rectangles = [
        {"x": 50, "y": 100, "width": 200, "height": 120},
        {"x": 450, "y": 100, "width": 200, "height": 120},
    ]
    words = [
        {"text": "Alpha", "conf": 95.0, "bbox": (80, 145, 70, 24)},
        {"text": "CAN", "conf": 93.0, "bbox": (300, 110, 50, 22)},
        {"text": "uint16_t", "conf": 88.0, "bbox": (290, 180, 80, 22)},
        {"text": "Beta", "conf": 94.0, "bbox": (500, 145, 60, 24)},
    ]

    labeled = associate_component_labels(rectangles, words)
    assert [line["text"] for line in labeled[0]["lines"]] == ["Alpha"]
    assert [line["text"] for line in labeled[1]["lines"]] == ["Beta"]


def test_associate_component_labels_groups_multiline_words_and_preserves_metadata() -> None:
    """Words in one component are grouped by vertical proximity and ordered left-to-right."""
    rectangles = [{"x": 100, "y": 100, "width": 300, "height": 180}]
    # Intentionally shuffled order to test sorting by line y then word x.
    words = [
        {"text": "Node", "conf": 91.5, "bbox": (250, 142, 70, 26)},
        {"text": "v2", "conf": 84.0, "bbox": (235, 200, 35, 22)},
        {"text": "Primary", "conf": 96.0, "bbox": (140, 140, 95, 28)},
        {"text": "Rev", "conf": 89.25, "bbox": (175, 201, 48, 22)},
    ]

    labeled = associate_component_labels(rectangles, words)
    assert len(labeled) == 1
    lines = labeled[0]["lines"]
    assert [line["text"] for line in lines] == ["Primary Node", "Rev v2"]

    assert lines[0]["words"] == [
        {"text": "Primary", "conf": 96.0, "bbox": (140, 140, 95, 28)},
        {"text": "Node", "conf": 91.5, "bbox": (250, 142, 70, 26)},
    ]
    assert lines[1]["words"] == [
        {"text": "Rev", "conf": 89.25, "bbox": (175, 201, 48, 22)},
        {"text": "v2", "conf": 84.0, "bbox": (235, 200, 35, 22)},
    ]


def test_associate_component_labels_empty_ocr_results() -> None:
    """Empty OCR word list returns each rectangle with an empty lines list."""
    rectangles = [
        {"x": 48, "y": 138, "width": 384, "height": 174},
        {"x": 908, "y": 138, "width": 384, "height": 174},
    ]

    labeled = associate_component_labels(rectangles, [])
    assert labeled == [
        {"x": 48, "y": 138, "width": 384, "height": 174, "lines": []},
        {"x": 908, "y": 138, "width": 384, "height": 174, "lines": []},
    ]


def test_detect_arrows_on_demo_png() -> None:
    """Detect C1->C2 and C3->C2 connections in fixtures/demo.png without warnings."""
    image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    rectangles = detect_rectangles(image)
    result = detect_arrows(image, rectangles)

    assert result["warnings"] == []
    connections = result["connections"]
    assert len(connections) == 2

    assert (connections[0]["source_id"], connections[0]["target_id"]) == ("C1", "C2")
    assert connections[0]["direction"] == "right"
    assert 0.0 < connections[0]["confidence"] <= 1.0
    assert set(connections[0]["bbox"].keys()) == {"x", "y", "width", "height"}

    assert (connections[1]["source_id"], connections[1]["target_id"]) == ("C3", "C2")
    assert connections[1]["direction"] == "left"
    assert 0.0 < connections[1]["confidence"] <= 1.0
    assert set(connections[1]["bbox"].keys()) == {"x", "y", "width", "height"}


def test_detect_arrows_synthetic_left_and_right() -> None:
    """Detect both right-pointing and left-pointing arrows in a synthetic diagram."""
    canvas = np.full((420, 1200, 3), 255, dtype=np.uint8)

    # Three component boxes in one row (C1, C2, C3) with internal noise/text lines.
    cv2.rectangle(canvas, (60, 120), (280, 280), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (490, 120), (710, 280), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (920, 120), (1140, 280), (0, 0, 0), thickness=3)
    cv2.putText(canvas, "BoxA", (110, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.putText(canvas, "BoxB", (540, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.putText(canvas, "BoxC", (970, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)

    # Left-pointing arrow between C1 and C2 (C2 -> C1), plus right-pointing arrow between C2 and C3 (C2 -> C3).
    cv2.arrowedLine(canvas, (485, 200), (285, 200), (0, 0, 0), thickness=2, tipLength=0.09)
    cv2.arrowedLine(canvas, (715, 200), (915, 200), (0, 0, 0), thickness=2, tipLength=0.09)

    rectangles = detect_rectangles(canvas)
    assert len(rectangles) == 3

    result = detect_arrows(canvas, rectangles)
    assert result["warnings"] == []
    pairs = [(c["source_id"], c["target_id"], c["direction"]) for c in result["connections"]]
    assert pairs == [("C2", "C1", "left"), ("C2", "C3", "right")]
    for conn in result["connections"]:
        assert 0.0 < conn["confidence"] <= 1.0


def test_detect_arrows_missing_arrowhead_and_ambiguous_bidirectional() -> None:
    """Reject plain lines and double-headed arrows as warnings without inventing edges."""
    canvas = np.full((420, 1200, 3), 255, dtype=np.uint8)

    cv2.rectangle(canvas, (60, 120), (280, 280), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (490, 120), (710, 280), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (920, 120), (1140, 280), (0, 0, 0), thickness=3)

    # Plain line without arrowhead between C1 and C2.
    cv2.line(canvas, (285, 200), (485, 200), (0, 0, 0), thickness=2)

    # Bidirectional arrow (arrowheads on both ends) between C2 and C3.
    cv2.arrowedLine(canvas, (715, 200), (915, 200), (0, 0, 0), thickness=2, tipLength=0.09)
    cv2.arrowedLine(canvas, (915, 200), (715, 200), (0, 0, 0), thickness=2, tipLength=0.09)

    rectangles = detect_rectangles(canvas)
    assert len(rectangles) == 3

    result = detect_arrows(canvas, rectangles)
    assert result["connections"] == []
    assert len(result["warnings"]) == 2
    joined_warnings = " ".join(result["warnings"]).lower()
    assert "missing arrowhead" in joined_warnings
    assert "both ends" in joined_warnings


def test_parse_interface_text_can_and_uart_samples() -> None:
    """Parse CAN Speed / uint16_t / speed and UART Status / uint8_t / status."""
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 434, "y": 210, "width": 467, "height": 32}},
        {"source_id": "C3", "target_id": "C2", "direction": "left", "bbox": {"x": 1299, "y": 210, "width": 467, "height": 32}},
    ]
    words = [
        {"text": "Speed", "conf": 94.0, "bbox": (650, 170, 80, 26)},
        {"text": "CAN", "conf": 96.0, "bbox": (572, 170, 68, 26)},
        {"text": "uint16_t", "conf": 90.0, "bbox": (565, 252, 85, 24)},
        {"text": "speed", "conf": 92.0, "bbox": (660, 254, 70, 22)},
        {"text": "UART", "conf": 88.0, "bbox": (1422, 171, 94, 25)},
        {"text": "Status", "conf": 96.0, "bbox": (1530, 170, 104, 26)},
        {"text": "uint8_t", "conf": 92.0, "bbox": (1437, 252, 94, 26)},
        {"text": "status", "conf": 96.0, "bbox": (1541, 255, 79, 21)},
    ]

    parsed = parse_interface_text(connections, words)
    assert len(parsed) == 2

    can_iface, uart_iface = parsed
    assert (can_iface["source_id"], can_iface["target_id"]) == ("C1", "C2")
    assert can_iface["name"] == "CAN Speed"
    assert can_iface["protocol"] == "CAN"
    assert can_iface["data_type"] == "uint16_t"
    assert can_iface["fields"] == ["speed"]
    assert can_iface["confidence"] == 0.93
    assert can_iface["warnings"] == []
    assert [line["text"] for line in can_iface["lines"]] == ["CAN Speed", "uint16_t speed"]
    assert can_iface["lines"][0]["words"][0]["conf"] == 96.0

    assert (uart_iface["source_id"], uart_iface["target_id"]) == ("C3", "C2")
    assert uart_iface["name"] == "UART Status"
    assert uart_iface["protocol"] == "UART"
    assert uart_iface["data_type"] == "uint8_t"
    assert uart_iface["fields"] == ["status"]
    assert uart_iface["confidence"] == 0.93
    assert uart_iface["warnings"] == []


def test_parse_interface_text_unknown_protocol_and_missing_metadata() -> None:
    """Return UNKNOWN protocol, null data_type, empty fields, and warnings without inventing data."""
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 300, "y": 200, "width": 300, "height": 30}},
        {"source_id": "C2", "target_id": "C3", "direction": "right", "bbox": {"x": 800, "y": 200, "width": 300, "height": 30}},
        {"source_id": "C3", "target_id": "C4", "direction": "right", "bbox": {"x": 1300, "y": 200, "width": 300, "height": 30}},
    ]
    words = [
        # Unknown protocol, valid data type and field.
        {"text": "Telemetry", "conf": 90.0, "bbox": (360, 160, 110, 24)},
        {"text": "uint32_t", "conf": 85.0, "bbox": (360, 245, 90, 24)},
        {"text": "counter", "conf": 89.0, "bbox": (460, 245, 80, 24)},
        # Known protocol, missing data type and missing field.
        {"text": "JTAG", "conf": 95.0, "bbox": (880, 160, 65, 24)},
        {"text": "Tap", "conf": 95.0, "bbox": (955, 160, 45, 24)},
        # Known protocol, data type present, missing field.
        {"text": "INTERNAL", "conf": 90.0, "bbox": (1360, 160, 95, 24)},
        {"text": "Bus", "conf": 90.0, "bbox": (1465, 160, 45, 24)},
        {"text": "uint16_t", "conf": 88.0, "bbox": (1400, 245, 90, 24)},
    ]

    parsed = parse_interface_text(connections, words)

    # Connector 1: unknown protocol
    assert parsed[0]["name"] == "Telemetry"
    assert parsed[0]["protocol"] == "UNKNOWN"
    assert parsed[0]["data_type"] == "uint32_t"
    assert parsed[0]["fields"] == ["counter"]
    assert any("unknown or missing protocol" in w.lower() for w in parsed[0]["warnings"])

    # Connector 2: missing data type and missing field
    assert parsed[1]["name"] == "JTAG Tap"
    assert parsed[1]["protocol"] == "JTAG"
    assert parsed[1]["data_type"] is None
    assert parsed[1]["fields"] == []
    warnings_2 = " ".join(parsed[1]["warnings"]).lower()
    assert "data type" in warnings_2
    assert "no field names" in warnings_2

    # Connector 3: missing field only
    assert parsed[2]["name"] == "INTERNAL Bus"
    assert parsed[2]["protocol"] == "INTERNAL"
    assert parsed[2]["data_type"] == "uint16_t"
    assert parsed[2]["fields"] == []
    assert any("no field names" in w.lower() for w in parsed[2]["warnings"])


def test_parse_interface_text_confidence_normalization_and_exclusion() -> None:
    """Normalize 0..100 confidences, use None when unavailable, and exclude outside/component text."""
    rectangles = [
        {"x": 40, "y": 130, "width": 220, "height": 160},
        {"x": 580, "y": 130, "width": 220, "height": 160},
    ]
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 265, "y": 195, "width": 310, "height": 30}},
    ]
    words = [
        # Inside component rectangles (must be excluded even if near edge).
        {"text": "Sensor", "conf": 99.0, "bbox": (210, 195, 45, 22)},
        {"text": "Gateway", "conf": 99.0, "bbox": (585, 195, 60, 22)},
        # Far outside vertical search band (must be excluded).
        {"text": "DiagramTitle", "conf": 98.0, "bbox": (340, 20, 150, 26)},
        # Connector words with unavailable confidence.
        {"text": "CAN", "conf": None, "bbox": (350, 160, 50, 22)},
        {"text": "Control", "conf": -1, "bbox": (410, 160, 80, 22)},
    ]

    parsed = parse_interface_text(connections, words, rectangles=rectangles)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "CAN Control"
    assert parsed[0]["protocol"] == "CAN"
    assert parsed[0]["confidence"] is None
    assert any("confidence unavailable" in w.lower() for w in parsed[0]["warnings"])

    # Now verify 0..100 normalization with mixed numeric values.
    words_with_conf = [
        {"text": "UART", "conf": 80.0, "bbox": (350, 160, 55, 22)},
        {"text": "Link", "conf": 90.0, "bbox": (415, 160, 50, 22)},
    ]
    parsed_conf = parse_interface_text(connections, words_with_conf, rectangles=rectangles)
    assert parsed_conf[0]["confidence"] == 0.85
    assert parsed_conf[0]["lines"][0]["words"][0]["conf"] == 80.0
    assert parsed_conf[0]["lines"][0]["words"][1]["conf"] == 90.0


def test_parse_interface_text_invalid_tokens_do_not_inflate_confidence() -> None:
    """Discarded symbols or unparsed tokens must lower, not inflate, reported confidence."""
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 300, "y": 200, "width": 300, "height": 30}},
    ]
    words = [
        {"text": "CAN", "conf": 60.0, "bbox": (400, 160, 50, 22)},
        {"text": "|<---|", "conf": 99.0, "bbox": (300, 200, 300, 30)},
        {"text": "uint]", "conf": 95.0, "bbox": (380, 245, 50, 22)},
        {"text": "6_", "conf": 95.0, "bbox": (440, 245, 30, 22)},
    ]

    parsed = parse_interface_text(connections, words)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "CAN"
    assert parsed[0]["protocol"] == "CAN"
    assert parsed[0]["data_type"] is None
    assert parsed[0]["fields"] == []
    # Valid token conf is 0.60 and 3 of 4 tokens were discarded/unparsed -> strictly below 0.60.
    assert parsed[0]["confidence"] is not None
    assert parsed[0]["confidence"] < 0.60


def test_preprocess_connector_crop_and_extract_connector_ocr_words() -> None:
    """Verify connector crop preprocessing and coordinate mapping on a synthetic diagram."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    canvas = np.full((340, 900, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (40, 90), (220, 250), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (680, 90), (860, 250), (0, 0, 0), thickness=3)
    cv2.arrowedLine(canvas, (225, 170), (675, 170), (0, 0, 0), thickness=2, tipLength=0.06)
    cv2.putText(canvas, "UART Link", (365, 145), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.putText(canvas, "uint8_t flag", (365, 215), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    sample_crop = canvas[110:155, 340:560]
    preprocessed = preprocess_connector_crop(sample_crop, scale=2, pad=20)
    assert preprocessed.ndim == 2
    assert preprocessed.shape == (sample_crop.shape[0] * 2 + 40, sample_crop.shape[1] * 2 + 40)
    assert set(np.unique(preprocessed)).issubset({0, 255})

    rectangles = detect_rectangles(canvas)
    arrows = detect_arrows(canvas, rectangles)
    words = extract_connector_ocr_words(canvas, arrows["connections"])
    assert len(words) >= 2
    for word in words:
        left, top, width, height = word["bbox"]
        assert 200 <= left <= 700
        assert 80 <= top <= 260
        assert width > 0 and height > 0
        assert 0.0 <= word["conf"] <= 100.0

    parsed = parse_interface_text(arrows["connections"], words, rectangles=rectangles)
    assert len(parsed) == 1
    assert parsed[0]["protocol"] == "UART"
    assert "UART" in (parsed[0]["name"] or "")


def test_parse_interface_text_on_demo_png() -> None:
    """Regression test for both connectors in fixtures/demo.png with preprocessed OCR."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    rectangles = detect_rectangles(image)
    arrows = detect_arrows(image, rectangles)
    words = extract_connector_ocr_words(image, arrows["connections"])

    parsed = parse_interface_text(arrows["connections"], words, rectangles=rectangles)
    assert len(parsed) == 2

    # First connector: recovers 'CAN Speed' and 'speed', keeps uncertain data_type as None with warning.
    c1_c2 = parsed[0]
    assert (c1_c2["source_id"], c1_c2["target_id"]) == ("C1", "C2")
    assert c1_c2["name"] == "CAN Speed"
    assert c1_c2["protocol"] == "CAN"
    assert c1_c2["data_type"] is None
    assert c1_c2["fields"] == ["speed"]
    assert 0.0 < c1_c2["confidence"] < 0.90
    assert c1_c2["reconstructed_tokens"] == []
    assert any(p["status"] == "uncertain" and p["text"] == "uintl6_t" for p in c1_c2["token_provenance"])
    assert any("data type" in w.lower() or "uncertain" in w.lower() for w in c1_c2["warnings"])
    # Original raw OCR tokens remain preserved in lines.
    assert [w["text"] for w in c1_c2["lines"][1]["words"]] == ["uintl", "6_t", "speed"]

    # Second connector: extracts UART Status / uint8_t / status cleanly.
    c3_c2 = parsed[1]
    assert (c3_c2["source_id"], c3_c2["target_id"]) == ("C3", "C2")
    assert c3_c2["name"] == "UART Status"
    assert c3_c2["protocol"] == "UART"
    assert c3_c2["data_type"] == "uint8_t"
    assert c3_c2["fields"] == ["status"]
    assert 0.0 < c3_c2["confidence"] <= 1.0
    assert c3_c2["reconstructed_tokens"] == []
    assert c3_c2["warnings"] == []


def test_reconstruct_fragmented_valid_types_with_provenance() -> None:
    """Reconstruct adjacent clean C/C++ type fragments while preserving raw tokens and provenance."""
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 300, "y": 200, "width": 320, "height": 30}},
        {"source_id": "C2", "target_id": "C3", "direction": "right", "bbox": {"x": 800, "y": 200, "width": 320, "height": 30}},
    ]
    words = [
        # Connector 1: 'uint' + '16_t' (gap=4) -> 'uint16_t'
        {"text": "CAN", "conf": 96.0, "bbox": (380, 160, 50, 22)},
        {"text": "Speed", "conf": 96.0, "bbox": (440, 160, 70, 22)},
        {"text": "uint", "conf": 90.0, "bbox": (360, 245, 40, 24)},
        {"text": "16_t", "conf": 84.0, "bbox": (404, 245, 42, 24)},
        {"text": "speed", "conf": 94.0, "bbox": (460, 245, 65, 24)},
        # Connector 2: 'uint8' + '_t' (gap=2) -> 'uint8_t'
        {"text": "UART", "conf": 92.0, "bbox": (880, 160, 55, 22)},
        {"text": "Link", "conf": 92.0, "bbox": (945, 160, 50, 22)},
        {"text": "uint8", "conf": 88.0, "bbox": (860, 245, 50, 24)},
        {"text": "_t", "conf": 82.0, "bbox": (912, 245, 18, 24)},
        {"text": "status", "conf": 96.0, "bbox": (945, 245, 65, 24)},
    ]

    parsed = parse_interface_text(connections, words)
    assert parsed[0]["data_type"] == "uint16_t"
    assert parsed[0]["fields"] == ["speed"]
    assert len(parsed[0]["reconstructed_tokens"]) == 1
    prov0 = parsed[0]["reconstructed_tokens"][0]
    assert prov0["text"] == "uint16_t"
    assert prov0["status"] == "accepted"
    assert prov0["conf"] == 84.0
    assert [src["text"] for src in prov0["reconstructed_from"]] == ["uint", "16_t"]
    # Original raw words on line 2 stay intact.
    assert [w["text"] for w in parsed[0]["lines"][1]["words"]] == ["uint", "16_t", "speed"]
    # Confidence uses conservative min(90, 84) = 84 for reconstructed token: (96+96+84+94)/400 = 0.925.
    assert parsed[0]["confidence"] == 0.925

    assert parsed[1]["data_type"] == "uint8_t"
    assert parsed[1]["fields"] == ["status"]
    assert parsed[1]["reconstructed_tokens"][0]["text"] == "uint8_t"
    assert parsed[1]["reconstructed_tokens"][0]["conf"] == 82.0


def test_ambiguous_fragments_wide_gap_and_unknown_types_stay_null() -> None:
    """Do not merge wide-gap fragments, stdint glyph corruptions, or unknown type names."""
    # Wide horizontal gap (30px > max_gap) must prevent merging 'uint' and '16_t'.
    wide_line = [
        {"text": "uint", "conf": 92.0, "bbox": (100, 245, 40, 24)},
        {"text": "16_t", "conf": 92.0, "bbox": (170, 245, 42, 24)},
        {"text": "speed", "conf": 95.0, "bbox": (230, 245, 60, 24)},
    ]
    eff, prov = reconstruct_line_tokens(wide_line)
    assert [w["text"] for w in eff] == ["uint", "16_t", "speed"]
    assert prov == []

    # Corrupted stdint-like fragments ('uintl' + '6_t') and unknown type text must keep data_type None.
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 300, "y": 200, "width": 320, "height": 30}},
        {"source_id": "C2", "target_id": "C3", "direction": "right", "bbox": {"x": 800, "y": 200, "width": 320, "height": 30}},
    ]
    words = [
        {"text": "CAN", "conf": 96.0, "bbox": (380, 160, 50, 22)},
        {"text": "Speed", "conf": 95.0, "bbox": (440, 160, 70, 22)},
        {"text": "uintl", "conf": 65.0, "bbox": (360, 245, 56, 24)},
        {"text": "6_t", "conf": 89.0, "bbox": (429, 245, 44, 24)},
        {"text": "speed", "conf": 96.0, "bbox": (481, 245, 84, 30)},
        {"text": "UART", "conf": 94.0, "bbox": (880, 160, 55, 22)},
        {"text": "Bus", "conf": 94.0, "bbox": (945, 160, 45, 22)},
        {"text": "rawbytes", "conf": 90.0, "bbox": (870, 245, 90, 24)},
    ]

    parsed = parse_interface_text(connections, words)
    assert parsed[0]["data_type"] is None
    assert parsed[0]["fields"] == ["speed"]
    assert parsed[0]["reconstructed_tokens"] == []
    assert parsed[0]["token_provenance"][0]["status"] == "uncertain"
    assert parsed[0]["confidence"] == 0.574
    assert any("uncertain" in w.lower() for w in parsed[0]["warnings"])

    assert parsed[1]["data_type"] is None
    assert parsed[1]["fields"] == []
    assert any("data type" in w.lower() for w in parsed[1]["warnings"])


def test_preprocess_connector_crop_variants() -> None:
    """Verify gray, otsu, adaptive, and inverted otsu preprocessing modes."""
    sample = np.full((30, 80, 3), 255, dtype=np.uint8)
    cv2.putText(sample, "uint8_t", (5, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    for method in ("otsu", "adaptive", "gray", "inv_otsu"):
        out = preprocess_connector_crop(sample, scale=2, pad=10, method=method)
        assert out.shape == (80, 180)
        assert out.dtype == np.uint8
    assert preprocess_connector_crop(sample, scale=2, pad=10, method="inv_otsu")[0, 0] == 0
    assert preprocess_connector_crop(sample, scale=2, pad=10, method="otsu")[0, 0] == 255


def test_extract_diagram_architecture_on_demo_png() -> None:
    """Assemble and validate shared Architecture from fixtures/demo.png."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")

    image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    arch = extract_diagram_architecture(image)

    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [c.id for c in arch.components] == ["C1", "C2", "C3"]
    assert arch.components[0].name == "Sensor ECU"
    assert "Gateway" in arch.components[1].name and "ECU" in arch.components[1].name
    assert arch.components[2].name == "Debug Console"

    assert len(arch.interfaces) == 2
    i1, i2 = arch.interfaces
    assert (i1.id, i1.source_id, i1.target_id) == ("I1", "C1", "C2")
    assert i1.name == "CAN Speed"
    assert i1.protocol == "CAN"
    assert i1.data_type is None
    assert i1.fields == ["speed"]
    assert i1.confidence is not None and 0.0 <= i1.confidence < 0.90

    assert (i2.id, i2.source_id, i2.target_id) == ("I2", "C3", "C2")
    assert i2.name == "UART Status"
    assert i2.protocol == "UART"
    assert i2.data_type == "uint8_t"
    assert i2.fields == ["status"]
    assert i2.confidence is not None and 0.0 <= i2.confidence <= 1.0

    assert any("uintl6_t" in w or "data type" in w.lower() for w in arch.warnings)


def test_assemble_architecture_row_order_and_interface_sorting() -> None:
    """Assign C1..C4 in row-then-column visual order and I1..I2 by source, target, name."""
    # Pass rectangles deliberately out of visual order across two rows.
    labeled_components = [
        {"x": 500, "y": 300, "width": 160, "height": 90, "lines": [{"text": "Actuator", "words": []}]},
        {"x": 50, "y": 300, "width": 160, "height": 90, "lines": [{"text": "Bridge", "words": []}]},
        {"x": 500, "y": 40, "width": 160, "height": 90, "lines": [{"text": "Controller", "words": []}]},
        {"x": 50, "y": 40, "width": 160, "height": 90, "lines": [{"text": "Input", "words": []}]},
    ]
    arrow_result = {
        "connections": [],
        "warnings": ["Ambiguous connector between C3 and C4: missing arrowhead."],
    }
    parsed_interfaces = [
        {
            "source_id": "C4",
            "target_id": "C3",
            "name": "JTAG Probe",
            "protocol": "JTAG",
            "data_type": None,
            "fields": [],
            "confidence": None,
            "warnings": ["Unknown or missing data type for connector C4 -> C3."],
        },
        {
            "source_id": "C1",
            "target_id": "C2",
            "name": "CAN Cmd",
            "protocol": "CAN",
            "data_type": "uint16_t",
            "fields": ["cmd"],
            "confidence": 0.91,
            "warnings": [],
        },
    ]

    arch = assemble_architecture(labeled_components, arrow_result, parsed_interfaces)
    assert [(c.id, c.name) for c in arch.components] == [
        ("C1", "Input"),
        ("C2", "Controller"),
        ("C3", "Bridge"),
        ("C4", "Actuator"),
    ]
    assert [(i.id, i.source_id, i.target_id, i.name) for i in arch.interfaces] == [
        ("I1", "C1", "C2", "CAN Cmd"),
        ("I2", "C4", "C3", "JTAG Probe"),
    ]
    assert arch.interfaces[1].data_type is None
    assert arch.interfaces[1].fields == []
    assert arch.interfaces[1].confidence is None
    assert len(arch.warnings) == 2


def test_assemble_architecture_rejects_unknown_component_reference() -> None:
    """Shared Architecture validation must reject interfaces referencing missing components."""
    labeled_components = [
        {"x": 50, "y": 50, "width": 150, "height": 80, "lines": [{"text": "ECU", "words": []}]},
    ]
    parsed_interfaces = [
        {
            "source_id": "C1",
            "target_id": "C99",
            "name": "CAN Link",
            "protocol": "CAN",
            "data_type": None,
            "fields": [],
            "confidence": None,
            "warnings": [],
        }
    ]
    with pytest.raises((ValueError, ValidationError)):
        assemble_architecture(labeled_components, {"connections": [], "warnings": []}, parsed_interfaces)


def _build_synthetic_diagram_pdf_bytes(*, pages: int = 1, encrypt_password: str | None = None) -> bytes:
    """Create an in-memory vector PDF diagram (optionally multi-page or encrypted)."""
    doc = fitz.open()
    page1 = doc.new_page(width=900, height=300)
    # Draw two boxes and a right-pointing arrow between them.
    page1.draw_rect(fitz.Rect(50, 80, 250, 210), color=(0, 0, 0), width=2)
    page1.draw_rect(fitz.Rect(620, 80, 820, 210), color=(0, 0, 0), width=2)
    page1.draw_line(fitz.Point(252, 145), fitz.Point(618, 145), color=(0, 0, 0), width=2)
    page1.draw_line(fitz.Point(604, 136), fitz.Point(618, 145), color=(0, 0, 0), width=2)
    page1.draw_line(fitz.Point(604, 154), fitz.Point(618, 145), color=(0, 0, 0), width=2)
    page1.insert_text(fitz.Point(105, 150), "UnitA", fontsize=14)
    page1.insert_text(fitz.Point(675, 150), "UnitB", fontsize=14)
    page1.insert_text(fitz.Point(390, 125), "CAN Bus", fontsize=14)
    page1.insert_text(fitz.Point(385, 175), "uint8_t val", fontsize=14)

    for p_idx in range(2, pages + 1):
        extra = doc.new_page(width=900, height=300)
        extra.draw_rect(fitz.Rect(100, 90, 320, 220), color=(0, 0, 0), width=2)
        extra.insert_text(fitz.Point(150, 155), f"IgnoredPage{p_idx}", fontsize=14)

    if encrypt_password:
        return doc.tobytes(
            encryption=fitz.PDF_ENCRYPT_AES_128,
            user_pw=encrypt_password,
            owner_pw=encrypt_password + "_owner",
        )
    return doc.tobytes()


def test_render_pdf_page_on_demo_pdf() -> None:
    """Render fixtures/demo.pdf at 144 DPI to a (450, 2200, 3) BGR NumPy array."""
    pdf_bytes = FIXTURE_DEMO_PDF.read_bytes()
    image, warnings = render_pdf_page(pdf_bytes, dpi=144)

    assert isinstance(image, np.ndarray)
    assert image.dtype == np.uint8
    assert image.shape == (450, 2200, 3)
    assert warnings == []


def test_extract_pdf_architecture_on_demo_pdf() -> None:
    """Extract three components and two directed interfaces from fixtures/demo.pdf."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")

    arch = extract_pdf_architecture(FIXTURE_DEMO_PDF.read_bytes(), dpi=144)
    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [c.id for c in arch.components] == ["C1", "C2", "C3"]
    assert [(i.id, i.source_id, i.target_id) for i in arch.interfaces] == [
        ("I1", "C1", "C2"),
        ("I2", "C3", "C2"),
    ]
    assert arch.interfaces[0].protocol == "CAN"
    assert arch.interfaces[1].protocol == "UART"


def test_render_and_extract_multipage_pdf_renders_first_page_with_warning() -> None:
    """A two-page PDF renders only page 1 and emits a multi-page warning."""
    two_page_pdf = _build_synthetic_diagram_pdf_bytes(pages=2)
    image, warnings = render_pdf_page(two_page_pdf, dpi=144)

    assert image.shape == (600, 1800, 3)
    assert len(warnings) == 1
    assert "page 1 only" in warnings[0].lower()
    assert "2 pages" in warnings[0].lower()

    # Verify geometry extraction sees only page 1 (2 boxes, not page 2's extra box).
    rects = detect_rectangles(image)
    assert len(rects) == 2

    arch = extract_pdf_architecture(two_page_pdf, dpi=144)
    assert [c.id for c in arch.components] == ["C1", "C2"]
    assert [(i.id, i.source_id, i.target_id) for i in arch.interfaces] == [("I1", "C1", "C2")]
    assert any("page 1 only" in w.lower() for w in arch.warnings)


def test_render_pdf_page_rejects_empty_and_non_pdf_bytes() -> None:
    """Empty bytes and non-PDF payloads (e.g., PNG bytes or plain text) raise ValueError."""
    with pytest.raises(ValueError, match="Empty"):
        render_pdf_page(b"")

    with pytest.raises(ValueError, match="valid PDF"):
        render_pdf_page(b"not a pdf payload at all")

    with pytest.raises(ValueError, match="valid PDF"):
        render_pdf_page(FIXTURE_DEMO.read_bytes())


def test_render_pdf_page_rejects_corrupt_and_encrypted_pdfs() -> None:
    """Corrupt PDF data and encrypted PDFs raise ValueError."""
    with pytest.raises(ValueError):
        render_pdf_page(b"%PDF-1.4\n%corrupt_truncated_body")

    encrypted_pdf = _build_synthetic_diagram_pdf_bytes(pages=1, encrypt_password="secret")
    with pytest.raises(ValueError, match="[Ee]ncrypt|password"):
        render_pdf_page(encrypted_pdf)


def test_render_pdf_page_rejects_oversized_bytes() -> None:
    """Payloads exceeding 5,000,000 bytes raise ValueError."""
    oversized = b"%PDF-1.4\n" + (b"0" * 5_000_001)
    with pytest.raises(ValueError, match="exceeds limit"):
        render_pdf_page(oversized)


def test_render_pdf_page_rejects_dimensions_exceeding_pixel_limit() -> None:
    """PDF page dimensions exceeding max_pixels raise ValueError without downscaling."""
    doc = fitz.open()
    doc.new_page(width=4000, height=4000)
    huge_pdf = doc.tobytes()

    with pytest.raises(ValueError, match="pixel limit"):
        render_pdf_page(huge_pdf, dpi=144, max_pixels=16_000_000)


@pytest.mark.parametrize("ext", [".jpg", ".jpeg"])
def test_decode_image_bytes_supports_jpg_and_jpeg(ext: str) -> None:
    """Decode in-memory JPG/JPEG streams from fixtures/demo.png into 3-channel BGR arrays."""
    png_image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    ok, encoded = cv2.imencode(ext, png_image, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok

    decoded = decode_image_bytes(encoded.tobytes())
    assert isinstance(decoded, np.ndarray)
    assert decoded.dtype == np.uint8
    assert decoded.ndim == 3
    assert decoded.shape == (450, 2200, 3)


def test_decode_image_bytes_rejects_empty_and_invalid_bytes() -> None:
    """Empty and corrupt image byte streams must raise ValueError."""
    with pytest.raises(ValueError, match="Empty"):
        decode_image_bytes(b"")

    with pytest.raises(ValueError, match="Failed to decode"):
        decode_image_bytes(b"\xff\xd8\xff\xe0corrupt-jpeg-payload")


@pytest.mark.parametrize("ext", [".jpg", ".jpeg"])
def test_extract_diagram_architecture_from_jpeg_stream(ext: str) -> None:
    """Extract a valid shared Architecture with 3 components and 2 interfaces from JPEG bytes."""
    tesseract_cmd = resolve_tesseract_cmd()
    if not tesseract_cmd:
        pytest.skip("Local Tesseract executable not found.")

    png_image = decode_image_bytes(FIXTURE_DEMO.read_bytes())
    ok, encoded = cv2.imencode(ext, png_image, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok

    jpeg_image = decode_image_bytes(encoded.tobytes())
    arch = extract_diagram_architecture(jpeg_image)

    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [c.id for c in arch.components] == ["C1", "C2", "C3"]
    assert [(i.id, i.source_id, i.target_id) for i in arch.interfaces] == [
        ("I1", "C1", "C2"),
        ("I2", "C3", "C2"),
    ]
    assert arch.interfaces[0].protocol == "CAN"
    assert arch.interfaces[1].protocol == "UART"
    for iface in arch.interfaces:
        assert iface.confidence is None or (0.0 <= iface.confidence <= 1.0)


def test_decode_image_bytes_enforces_max_pixels_limit() -> None:
    """Allow images within 16M pixels and reject images exceeding the decoded pixel limit."""
    small = np.full((100, 120, 3), 255, dtype=np.uint8)
    ok_small, enc_small = cv2.imencode(".png", small)
    assert ok_small
    decoded_small = decode_image_bytes(enc_small.tobytes())
    assert decoded_small.shape == (100, 120, 3)

    # Exceed custom low limit without altering default behavior.
    with pytest.raises(ValueError, match="pixel limit"):
        decode_image_bytes(enc_small.tobytes(), max_pixels=10_000)

    # Real >16,000,000 pixel solid PNG compresses small (~60 KB) but must trigger default 16M cap.
    huge = np.full((4100, 4100, 3), 255, dtype=np.uint8)
    ok_huge, enc_huge = cv2.imencode(".png", huge)
    assert ok_huge
    with pytest.raises(ValueError, match="16000000"):
        decode_image_bytes(enc_huge.tobytes())


def test_parse_interface_text_preserves_field_on_single_token_corrupted_stdint() -> None:
    """Single-token stdint corruption like 'uinti6_t speed' must retain 'speed' and keep data_type None."""
    connections = [
        {"source_id": "C1", "target_id": "C2", "direction": "right", "bbox": {"x": 300, "y": 200, "width": 320, "height": 30}},
    ]
    words = [
        {"text": "CAN", "conf": 95.0, "bbox": (380, 160, 50, 22)},
        {"text": "Speed", "conf": 94.0, "bbox": (440, 160, 70, 22)},
        {"text": "uinti6_t", "conf": 72.0, "bbox": (370, 245, 75, 24)},
        {"text": "speed", "conf": 96.0, "bbox": (455, 245, 65, 24)},
    ]

    parsed = parse_interface_text(connections, words)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "CAN Speed"
    assert parsed[0]["protocol"] == "CAN"
    assert parsed[0]["data_type"] is None
    assert parsed[0]["fields"] == ["speed"]
    assert any("uinti6_t" in w for w in parsed[0]["warnings"])


def test_extract_diagram_architecture_handles_runtime_tesseract_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Runtime TesseractError during OCR must preserve detected geometry and add a warning."""
    monkeypatch.setattr("t2.vision.resolve_tesseract_cmd", lambda: "tesseract")
    monkeypatch.setattr("t2.vision.pytesseract.get_tesseract_version", lambda: "5.4.0")
    monkeypatch.setattr("t2.vision.pytesseract.get_languages", lambda config="": ["eng"])

    def _boom(*args: object, **kwargs: object) -> list[dict[str, object]]:
        raise pytesseract.TesseractError(1, "simulated runtime ocr failure")

    monkeypatch.setattr("t2.vision.extract_ocr_words", _boom)

    canvas = np.full((340, 900, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (50, 90), (240, 250), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (660, 90), (850, 250), (0, 0, 0), thickness=3)
    cv2.arrowedLine(canvas, (245, 170), (655, 170), (0, 0, 0), thickness=2, tipLength=0.06)

    arch = extract_diagram_architecture(canvas)
    assert isinstance(arch, Architecture)
    assert [c.id for c in arch.components] == ["C1", "C2"]
    assert [(i.id, i.source_id, i.target_id) for i in arch.interfaces] == [("I1", "C1", "C2")]
    assert any("ocr unavailable or failed" in w.lower() for w in arch.warnings)
