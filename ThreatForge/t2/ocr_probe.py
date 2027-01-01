"""Milestone 1 local image decoding and OCR probe for ThreatForge T2."""
from __future__ import annotations

import math
import os
from pathlib import Path
import shutil

import cv2
import numpy as np
import pytesseract
from pytesseract import Output, TesseractError, TesseractNotFoundError

DEFAULT_IMAGE = Path(__file__).resolve().parent.parent / "fixtures" / "demo.png"
MAX_IMAGE_PIXELS = 16_000_000

WINDOWS_TESSERACT_CANDIDATES = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
)


def decode_image_bytes(content: bytes, *, max_pixels: int = MAX_IMAGE_PIXELS) -> np.ndarray:
    """Decode raw image bytes into a BGR NumPy array using OpenCV, enforcing max_pixels."""
    if max_pixels <= 0:
        raise ValueError("Image max_pixels limit must be positive.")
    if not isinstance(content, (bytes, bytearray)) or not content:
        raise ValueError("Empty image byte buffer.")
    buffer = np.frombuffer(bytes(content), dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ValueError("Failed to decode image bytes with cv2.imdecode.")
    height, width = image.shape[:2]
    if height <= 0 or width <= 0:
        raise ValueError("Decoded image has non-positive dimensions.")
    if width * height > max_pixels:
        raise ValueError(
            f"Decoded image dimensions ({width}x{height}) exceed pixel limit of {max_pixels}."
        )
    return image


def resolve_tesseract_cmd() -> str | None:
    """Locate the local Tesseract executable on PATH or standard Windows locations."""
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    for candidate in WINDOWS_TESSERACT_CANDIDATES:
        if candidate.is_file():
            return str(candidate)
    return None


def parse_confidence(raw_conf: object) -> float | None:
    """Return a raw Tesseract percentage (0 to 100 inclusive), or None if invalid."""
    try:
        value = float(raw_conf)
    except (TypeError, ValueError, OverflowError):
        return None
    if math.isnan(value) or math.isinf(value) or not 0 <= value <= 100:
        return None
    return value


def extract_ocr_words(image: np.ndarray, lang: str = "eng") -> list[dict[str, object]]:
    """Run local Tesseract OCR word-box extraction on a decoded BGR image."""
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    data = pytesseract.image_to_data(rgb, lang=lang, output_type=Output.DICT)
    words: list[dict[str, object]] = []
    count = len(data.get("text", []))
    for idx in range(count):
        token = str(data["text"][idx]).strip()
        if not token:
            continue
        conf = parse_confidence(data["conf"][idx])
        if conf is None:
            continue
        words.append(
            {
                "text": token,
                "conf": conf,
                "bbox": (
                    int(data["left"][idx]),
                    int(data["top"][idx]),
                    int(data["width"][idx]),
                    int(data["height"][idx]),
                ),
            }
        )
    return words


def run_probe(image_path: Path = DEFAULT_IMAGE) -> int:
    """Decode the target image and print dimensions and OCR word boxes if available."""
    raw_bytes = image_path.read_bytes()
    image = decode_image_bytes(raw_bytes)
    height, width = image.shape[:2]
    print(f"Decoded {image_path.name}: width={width}, height={height}, bytes={len(raw_bytes)}")

    tesseract_cmd = resolve_tesseract_cmd()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        version = pytesseract.get_tesseract_version()
        languages = pytesseract.get_languages(config="")
    except (TesseractNotFoundError, TesseractError, OSError) as exc:
        print(f"Tesseract unavailable ({exc}). Image decoding verified; OCR skipped.")
        return 0

    print(f"Tesseract version: {version} | languages: {', '.join(languages)}")
    if "eng" not in languages:
        print("Tesseract 'eng' traineddata not found. OCR skipped.")
        return 0

    words = extract_ocr_words(image, lang="eng")
    print(f"Detected {len(words)} OCR word(s):")
    for item in words:
        left, top, box_w, box_h = item["bbox"]
        print(
            f"  word={item['text']!r} conf={item['conf']:.2f} "
            f"bbox=(left={left}, top={top}, width={box_w}, height={box_h})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(run_probe())
