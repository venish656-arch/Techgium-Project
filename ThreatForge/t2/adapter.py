"""ThreatForge T2 adapter dispatching diagram images, PDFs, and ARXML/XML to real extractors."""
from __future__ import annotations

from pathlib import Path

from shared.models import Architecture
from t2.arxml import extract_arxml_architecture
from t2.ocr_probe import decode_image_bytes
from t2.vision import extract_diagram_architecture, extract_pdf_architecture

MODE = "implemented"
MAX_DESIGN_BYTES = 5_000_000

IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg"})
PDF_EXTENSIONS = frozenset({".pdf"})
ARXML_EXTENSIONS = frozenset({".arxml", ".xml"})


def extract(filename: str, content: bytes) -> Architecture:
    """Extract a validated shared ``Architecture`` from PNG, JPG/JPEG, PDF, or ARXML/XML bytes."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Design filename must be a non-empty string.")
    if not isinstance(content, (bytes, bytearray)) or not content:
        raise ValueError("Design content must be non-empty bytes.")

    raw_bytes = bytes(content)
    if len(raw_bytes) > MAX_DESIGN_BYTES:
        raise ValueError(
            f"Design size {len(raw_bytes)} exceeds limit of {MAX_DESIGN_BYTES} bytes."
        )

    ext = Path(filename.strip()).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        image = decode_image_bytes(raw_bytes)
        return extract_diagram_architecture(image)
    if ext in PDF_EXTENSIONS:
        return extract_pdf_architecture(raw_bytes)
    if ext in ARXML_EXTENSIONS:
        return extract_arxml_architecture(raw_bytes)

    raise ValueError(
        f"Unsupported design file extension {ext or '<none>'!r}; expected .png, .jpg, .jpeg, .pdf, .arxml, or .xml."
    )
