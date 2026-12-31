"""Integration tests for Milestone 4.1 dispatch in t2/adapter.py."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from shared.models import Architecture
from t2 import adapter
from t2.ocr_probe import decode_image_bytes, resolve_tesseract_cmd

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
DEMO_PNG = FIXTURES_DIR / "demo.png"
DEMO_PDF = FIXTURES_DIR / "demo.pdf"


def _require_tesseract() -> None:
    if not resolve_tesseract_cmd():
        pytest.skip("Local Tesseract executable not found for end-to-end OCR assertion.")


def _make_jpeg_bytes(ext: str) -> bytes:
    png_img = decode_image_bytes(DEMO_PNG.read_bytes())
    ok, buf = cv2.imencode(ext, png_img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok
    return buf.tobytes()


def test_adapter_mode_is_implemented() -> None:
    """Verify T2 adapter MODE is activated as 'implemented'."""
    assert adapter.MODE == "implemented"


@pytest.mark.parametrize("filename", ["demo.png", "nested/DEMO.PNG"])
def test_extract_dispatch_png(filename: str) -> None:
    """Extract 3 components and 2 directed interfaces from demo.png regardless of case."""
    _require_tesseract()
    arch = adapter.extract(filename, DEMO_PNG.read_bytes())

    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [(c.id, c.name) for c in arch.components] == [
        ("C1", "Sensor ECU"),
        ("C2", "Gateway ECU"),
        ("C3", "Debug Console"),
    ]
    assert [(i.id, i.source_id, i.target_id, i.protocol) for i in arch.interfaces] == [
        ("I1", "C1", "C2", "CAN"),
        ("I2", "C3", "C2", "UART"),
    ]
    assert arch.interfaces[0].data_type == "uint16_t"
    assert arch.interfaces[0].name == "CAN Speed"
    assert arch.interfaces[0].fields == ["speed"]
    assert arch.interfaces[1].name == "UART Status"
    assert arch.interfaces[1].data_type == "uint8_t"
    assert arch.interfaces[1].fields == ["status"]


@pytest.mark.parametrize("filename,ext", [("diagram.jpg", ".jpg"), ("DIAGRAM.JPEG", ".jpeg")])
def test_extract_dispatch_jpg_and_jpeg(filename: str, ext: str) -> None:
    """Extract 3 components and 2 directed interfaces from in-memory JPG/JPEG streams."""
    _require_tesseract()
    arch = adapter.extract(filename, _make_jpeg_bytes(ext))

    assert isinstance(arch, Architecture)
    assert [c.id for c in arch.components] == ["C1", "C2", "C3"]
    assert [(i.id, i.source_id, i.target_id, i.protocol) for i in arch.interfaces] == [
        ("I1", "C1", "C2", "CAN"),
        ("I2", "C3", "C2", "UART"),
    ]


@pytest.mark.parametrize("filename", ["demo.pdf", "DOCS/DEMO.PDF"])
def test_extract_dispatch_pdf(filename: str) -> None:
    """Extract 3 components and 2 directed interfaces from fixtures/demo.pdf."""
    _require_tesseract()
    arch = adapter.extract(filename, DEMO_PDF.read_bytes())

    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [(c.id, c.name) for c in arch.components] == [
        ("C1", "Sensor ECU"),
        ("C2", "Gateway ECU"),
        ("C3", "Debug Console"),
    ]
    assert [(i.id, i.source_id, i.target_id, i.protocol) for i in arch.interfaces] == [
        ("I1", "C1", "C2", "CAN"),
        ("I2", "C3", "C2", "UART"),
    ]
    assert [(i.name, i.data_type, i.fields) for i in arch.interfaces] == [
        ("CAN Speed", "uint16_t", ["speed"]), ("UART Status", "uint8_t", ["status"])
    ]


@pytest.mark.parametrize("filename", ["system.arxml", "SYSTEM.XML"])
def test_extract_dispatch_arxml_and_xml(filename: str) -> None:
    """Dispatch .arxml and uppercase .XML to the namespace-aware ARXML extractor."""
    payload = b"""<?xml version="1.0" encoding="UTF-8"?>
<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Pkg</SHORT-NAME>
      <ELEMENTS>
        <IMPLEMENTATION-DATA-TYPE><SHORT-NAME>uint16_t</SHORT-NAME></IMPLEMENTATION-DATA-TYPE>
        <SENDER-RECEIVER-INTERFACE protocol="CAN">
          <SHORT-NAME>WheelIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>rpm</SHORT-NAME>
              <TYPE-TREF>/Pkg/uint16_t</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>WheelType</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>OutRpm</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/Pkg/WheelIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>Top</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Controller</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>WheelSensor</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>WheelToCtrl</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Top/WheelSensor</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/Pkg/WheelType/OutRpm</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Top/Controller</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = adapter.extract(filename, payload)
    assert isinstance(arch, Architecture)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "Controller"), ("C2", "WheelSensor")]
    assert len(arch.interfaces) == 1
    iface = arch.interfaces[0]
    assert (iface.id, iface.name, iface.source_id, iface.target_id) == ("I1", "WheelToCtrl", "C2", "C1")
    assert iface.protocol == "CAN"
    assert iface.data_type == "uint16_t"
    assert iface.fields == ["rpm"]
    assert iface.confidence is None


def test_extract_dispatch_fallback_without_tesseract(monkeypatch: pytest.MonkeyPatch) -> None:
    """When OCR words are mocked at the boundary, PNG dispatch returns a valid Architecture."""
    monkeypatch.setattr("t2.vision.resolve_tesseract_cmd", lambda: None)
    monkeypatch.setattr("t2.vision.pytesseract.get_tesseract_version", lambda: (_ for _ in ()).throw(OSError("missing")))

    canvas = np.full((340, 900, 3), 255, dtype=np.uint8)
    cv2.rectangle(canvas, (50, 90), (240, 250), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (660, 90), (850, 250), (0, 0, 0), thickness=3)
    cv2.arrowedLine(canvas, (245, 170), (655, 170), (0, 0, 0), thickness=2, tipLength=0.06)
    ok, buf = cv2.imencode(".png", canvas)
    assert ok

    arch = adapter.extract("synthetic.png", buf.tobytes())
    assert [c.id for c in arch.components] == ["C1", "C2"]
    assert [(i.id, i.source_id, i.target_id) for i in arch.interfaces] == [("I1", "C1", "C2")]
    assert any("tesseract" in w.lower() for w in arch.warnings)


def test_extract_independent_multi_row_layout() -> None:
    """Extract a 2x2 multi-row synthetic diagram distinct from fixtures/demo.png."""
    _require_tesseract()

    canvas = np.full((620, 1000, 3), 255, dtype=np.uint8)
    # Row 1: BrakeECU -> ControlHub (right-pointing CAN arrow)
    cv2.rectangle(canvas, (60, 70), (280, 210), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (720, 70), (940, 210), (0, 0, 0), thickness=3)
    cv2.putText(canvas, "BrakeECU", (95, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    cv2.putText(canvas, "ControlHub", (745, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.arrowedLine(canvas, (285, 140), (715, 140), (0, 0, 0), thickness=2, tipLength=0.06)
    cv2.putText(canvas, "CAN Brake", (425, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.putText(canvas, "uint8_t pressure", (395, 185), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    # Row 2: Radar -> Logger (left-pointing UART arrow)
    cv2.rectangle(canvas, (60, 380), (280, 520), (0, 0, 0), thickness=3)
    cv2.rectangle(canvas, (720, 380), (940, 520), (0, 0, 0), thickness=3)
    cv2.putText(canvas, "Logger", (115, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 0), 2)
    cv2.putText(canvas, "Radar", (785, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 0), 2)
    cv2.arrowedLine(canvas, (715, 450), (285, 450), (0, 0, 0), thickness=2, tipLength=0.06)
    cv2.putText(canvas, "UART Echo", (425, 425), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.putText(canvas, "uint16_t dist", (410, 495), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    ok, encoded = cv2.imencode(".png", canvas)
    assert ok

    arch = adapter.extract("independent_layout.png", encoded.tobytes())
    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert [c.id for c in arch.components] == ["C1", "C2", "C3", "C4"]
    assert "Brake" in arch.components[0].name
    assert "Control" in arch.components[1].name
    assert "Logger" in arch.components[2].name
    assert "Radar" in arch.components[3].name

    assert len(arch.interfaces) == 2
    i1, i2 = arch.interfaces
    assert (i1.id, i1.source_id, i1.target_id, i1.protocol) == ("I1", "C1", "C2", "CAN")
    assert "CAN" in i1.name
    assert (i2.id, i2.source_id, i2.target_id, i2.protocol) == ("I2", "C4", "C3", "UART")
    assert "UART" in i2.name


def test_extract_rejects_invalid_filenames_extensions_and_sizes() -> None:
    """Reject empty filenames, unsupported extensions, empty bytes, and >5 MB inputs."""
    with pytest.raises(ValueError, match="filename"):
        adapter.extract("", b"abc")

    with pytest.raises(ValueError, match="filename"):
        adapter.extract("   ", b"abc")

    for bad_name in ("notes.txt", "firmware.c", "no_extension"):
        with pytest.raises(ValueError, match="Unsupported design file extension"):
            adapter.extract(bad_name, b"abc")

    with pytest.raises(ValueError, match="non-empty bytes"):
        adapter.extract("demo.png", b"")

    oversized = b"\x89PNG\r\n\x1a\n" + b"0" * 5_000_000
    with pytest.raises(ValueError, match="exceeds limit"):
        adapter.extract("huge.png", oversized)


def test_extract_rejects_corrupt_or_mismatched_payloads() -> None:
    """Reject corrupt image/PDF/XML bytes and PNG bytes disguised as PDF or ARXML."""
    with pytest.raises(ValueError, match="Failed to decode"):
        adapter.extract("bad.png", b"not-a-png")

    with pytest.raises(ValueError, match="Failed to decode"):
        adapter.extract("bad.jpg", b"not-a-jpeg")

    with pytest.raises(ValueError):
        adapter.extract("bad.pdf", b"%PDF-1.4\ncorrupt")

    with pytest.raises(ValueError, match="Malformed"):
        adapter.extract("bad.arxml", b"<AUTOSAR><UNCLOSED></AUTOSAR>")

    png_bytes = DEMO_PNG.read_bytes()
    with pytest.raises(ValueError, match="valid PDF"):
        adapter.extract("disguised.pdf", png_bytes)

    with pytest.raises(ValueError, match="UTF-8|Malformed|encoding"):
        adapter.extract("disguised.arxml", png_bytes)
