"""OpenCV diagram geometry and OCR label association utilities for ThreatForge T2."""
from __future__ import annotations

import math
import re

import cv2
import fitz
import numpy as np
import pytesseract
from pytesseract import Output, TesseractError, TesseractNotFoundError

from shared.models import Architecture, Component, Interface
from t2 import label_ocr
from t2 import technical_ocr as tech
from t2.geometry import orient, prepare_image, refine, without_frames
from t2.ocr_probe import extract_ocr_words, parse_confidence, resolve_tesseract_cmd

VALID_PROTOCOLS = ("CAN", "UART", "JTAG", "INTERNAL")

_SINGLE_WORD_C_TYPES = frozenset(
    {
        "void",
        "bool",
        "_bool",
        "char",
        "short",
        "int",
        "long",
        "float",
        "double",
        "size_t",
        "ssize_t",
        "ptrdiff_t",
        "intptr_t",
        "uintptr_t",
    }
)
_C_TYPE_QUALIFIERS = frozenset({"const", "volatile", "signed", "unsigned", "struct"})
_C_TYPE_PATTERN = re.compile(r"^(?:u?int(?:8|16|32|64)_t|float(?:32|64)_t|[A-Za-z_][A-Za-z0-9_]*_t)\*?$")
_GARBLED_T_SUFFIX_PATTERN = re.compile(r"^[A-Za-z0-9_]+_t\*?$")
_C_IDENT_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ALNUM_PATTERN = re.compile(r"[A-Za-z0-9]")


def _word_bbox(word: dict[str, object]) -> tuple[int, int, int, int]:
    """Extract (left, top, width, height) from an OCR word entry."""
    bbox = word["bbox"]
    if isinstance(bbox, dict):
        return (
            int(bbox["left"]),
            int(bbox["top"]),
            int(bbox["width"]),
            int(bbox["height"]),
        )
    left, top, width, height = bbox
    return (int(left), int(top), int(width), int(height))


def _point_in_rectangle(cx: float, cy: float, rect: dict[str, int]) -> bool:
    """Return True if point (cx, cy) lies inside or on the boundary of rect."""
    rx = rect["x"]
    ry = rect["y"]
    return rx <= cx <= rx + rect["width"] and ry <= cy <= ry + rect["height"]


def _group_words_into_lines(words: list[dict[str, object]]) -> list[dict[str, object]]:
    """Group OCR words into top-to-bottom lines sorted left-to-right."""
    if not words:
        return []

    items = []
    for word in words:
        left, top, width, height = _word_bbox(word)
        cy = top + height / 2.0
        items.append((cy, left, top, height, word))

    # Order top-to-bottom first, then left-to-right before clustering into lines.
    items.sort(key=lambda item: (item[0], item[1]))

    clusters: list[list[tuple[float, int, int, int, dict[str, object]]]] = []
    cluster_stats: list[tuple[float, float]] = []

    for item in items:
        cy, _, _, height, _ = item
        placed = False
        for idx, (mean_cy, max_h) in enumerate(cluster_stats):
            tolerance = max(6.0, 0.6 * max(max_h, float(height)))
            if abs(cy - mean_cy) <= tolerance:
                clusters[idx].append(item)
                n = len(clusters[idx])
                new_mean_cy = (mean_cy * (n - 1) + cy) / n
                cluster_stats[idx] = (new_mean_cy, max(max_h, float(height)))
                placed = True
                break
        if not placed:
            clusters.append([item])
            cluster_stats.append((cy, float(height)))

    # Sort clusters top-to-bottom by average y, and words within each cluster left-to-right.
    clusters.sort(key=lambda grp: sum(item[2] for item in grp) / len(grp))
    lines: list[dict[str, object]] = []
    for grp in clusters:
        grp.sort(key=lambda item: (item[1], item[2]))
        preserved_words = [
            {
                "text": str(item[4]["text"]).strip(),
                "conf": item[4]["conf"],
                "bbox": item[4]["bbox"],
            }
            for item in grp
        ]
        lines.append(
            {
                "text": " ".join(w["text"] for w in preserved_words),
                "words": preserved_words,
            }
        )
    return lines


def associate_component_labels(
    rectangles: list[dict[str, int]],
    words: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Associate OCR words with enclosing component rectangles and group into lines.

    Words whose bounding-box centers fall outside all rectangles (such as connector
    labels) are excluded. Preserves original OCR ``conf`` and ``bbox`` values.
    """
    assigned: list[list[dict[str, object]]] = [[] for _ in rectangles]

    for word in words:
        token = str(word.get("text", "")).strip()
        if not token:
            continue
        left, top, width, height = _word_bbox(word)
        cx = left + width / 2.0
        cy = top + height / 2.0

        # If rectangles overlap, prefer the smallest enclosing rectangle.
        best_idx: int | None = None
        best_area: int | None = None
        for idx, rect in enumerate(rectangles):
            if _point_in_rectangle(cx, cy, rect):
                area = rect["width"] * rect["height"]
                if best_area is None or area < best_area:
                    best_idx = idx
                    best_area = area

        if best_idx is not None:
            assigned[best_idx].append(word)

    labeled: list[dict[str, object]] = []
    for rect, rect_words in zip(rectangles, assigned):
        labeled.append(
            {
                "x": int(rect["x"]),
                "y": int(rect["y"]),
                "width": int(rect["width"]),
                "height": int(rect["height"]),
                "lines": _group_words_into_lines(label_ocr.distinct(rect_words)),
            }
        )
    return labeled


def _to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert a BGR, BGRA, or grayscale image array to single-channel grayscale."""
    if image is None or image.size == 0:
        raise ValueError("Input image is empty.")
    if image.ndim == 2:
        return image
    if image.ndim == 3 and image.shape[2] == 4:
        return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
    if image.ndim == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    raise ValueError(f"Unsupported image shape for grayscale conversion: {image.shape}")


def _intersection_area(a: dict[str, int], b: dict[str, int]) -> int:
    """Compute pixel intersection area between two axis-aligned boxes."""
    x_left = max(a["x"], b["x"])
    y_top = max(a["y"], b["y"])
    x_right = min(a["x"] + a["width"], b["x"] + b["width"])
    y_bottom = min(a["y"] + a["height"], b["y"] + b["height"])
    if x_right <= x_left or y_bottom <= y_top:
        return 0
    return (x_right - x_left) * (y_bottom - y_top)


def _deduplicate_boxes(boxes: list[dict[str, int]], containment_threshold: float = 0.80) -> list[dict[str, int]]:
    """Keep the outer rectangle when inner/outer border contours overlap strongly."""
    ordered = sorted(boxes, key=lambda b: b["width"] * b["height"], reverse=True)
    kept: list[dict[str, int]] = []
    for candidate in ordered:
        cand_area = candidate["width"] * candidate["height"]
        if cand_area <= 0:
            continue
        is_duplicate = False
        for existing in kept:
            overlap = _intersection_area(candidate, existing)
            if overlap / cand_area >= containment_threshold:
                is_duplicate = True
                break
        if not is_duplicate:
            kept.append(candidate)
    return kept


def detect_rectangles(image: np.ndarray) -> list[dict[str, int]]:
    """Detect rectangular component boxes in a diagram image using OpenCV contours.

    Returns bounding boxes sorted left-to-right, then top-to-bottom, each with
    keys ``x``, ``y``, ``width``, and ``height``.
    """
    gray = _to_grayscale(image)
    img_h, img_w = gray.shape[:2]
    img_area = img_w * img_h

    _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    candidates: list[dict[str, int]] = []
    for contour in contours:
        x, y, width, height = cv2.boundingRect(contour)
        if width < 60 or height < 40:
            continue
        box_area = width * height
        if width >= .98 * img_w and height >= .98 * img_h and box_area >= .97 * img_area:
            continue

        perimeter = cv2.arcLength(contour, True)
        if perimeter <= 0:
            continue
        approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        if len(approx) != 4 or not cv2.isContourConvex(approx):
            continue

        contour_area = cv2.contourArea(contour)
        fill_ratio = contour_area / float(box_area)
        if fill_ratio < 0.85:
            continue

        candidates.append(
            {
                "x": int(x),
                "y": int(y),
                "width": int(width),
                "height": int(height),
            }
        )

    deduped = _deduplicate_boxes(list(without_frames(candidates, gray.shape)))
    deduped.sort(key=lambda b: (b["x"], b["y"], b["width"], b["height"]))
    return deduped


def _assign_component_ids(rectangles: list[dict[str, int]]) -> list[dict[str, object]]:
    """Order rectangles in visual row-major order and assign deterministic C1..Cn IDs."""
    if not rectangles:
        return []

    rects_with_center = []
    for rect in rectangles:
        x = int(rect["x"])
        y = int(rect["y"])
        w = int(rect["width"])
        h = int(rect["height"])
        rects_with_center.append((y + h / 2.0, x, y, w, h))

    rects_with_center.sort(key=lambda item: (item[0], item[1]))

    rows: list[list[tuple[float, int, int, int, int]]] = []
    row_stats: list[tuple[float, float]] = []
    for item in rects_with_center:
        cy, _, _, _, h = item
        placed = False
        for idx, (mean_cy, min_h) in enumerate(row_stats):
            if abs(cy - mean_cy) <= 0.5 * min(min_h, float(h)):
                rows[idx].append(item)
                n = len(rows[idx])
                row_stats[idx] = ((mean_cy * (n - 1) + cy) / n, min(min_h, float(h)))
                placed = True
                break
        if not placed:
            rows.append([item])
            row_stats.append((cy, float(h)))

    rows.sort(key=lambda grp: sum(item[0] for item in grp) / len(grp))
    ordered: list[dict[str, object]] = []
    counter = 1
    for grp in rows:
        grp.sort(key=lambda item: (item[1], item[2]))
        for _, x, y, w, h in grp:
            ordered.append(
                {
                    "id": f"C{counter}",
                    "order": counter,
                    "x": x,
                    "y": y,
                    "width": w,
                    "height": h,
                }
            )
            counter += 1
    return ordered


def _intervals_overlap(a0: int, a1: int, b0: int, b1: int, min_overlap: int = 1) -> bool:
    """Return True if integer intervals [a0, a1) and [b0, b1) overlap by at least min_overlap."""
    return min(a1, b1) - max(a0, b0) >= min_overlap


def _find_bridged_pair(
    bbox: tuple[int, int, int, int],
    components: list[dict[str, object]],
) -> tuple[dict[str, object], dict[str, object]] | None:
    """Match a horizontal connector bbox to the nearest left and right components it bridges."""
    cx, cy, cw, ch = bbox
    c_right = cx + cw
    c_bottom = cy + ch

    left_candidates = [
        comp
        for comp in components
        if comp["x"] + comp["width"] <= cx + 8
        and _intervals_overlap(cy, c_bottom, comp["y"], comp["y"] + comp["height"], min_overlap=1)
    ]
    right_candidates = [
        comp
        for comp in components
        if comp["x"] >= c_right - 8
        and _intervals_overlap(cy, c_bottom, comp["y"], comp["y"] + comp["height"], min_overlap=1)
    ]
    if not left_candidates or not right_candidates:
        return None

    left_comp = max(left_candidates, key=lambda c: c["x"] + c["width"])
    right_comp = min(right_candidates, key=lambda c: c["x"])

    gap = right_comp["x"] - (left_comp["x"] + left_comp["width"])
    if gap <= 0 or cw < 0.50 * gap:
        return None

    # Ensure no third component sits directly between left_comp and right_comp in this corridor.
    gap_start = left_comp["x"] + left_comp["width"]
    gap_end = right_comp["x"]
    band_top = max(left_comp["y"], right_comp["y"])
    band_bottom = min(left_comp["y"] + left_comp["height"], right_comp["y"] + right_comp["height"])
    for other in components:
        if other["id"] in (left_comp["id"], right_comp["id"]):
            continue
        other_mid_x = other["x"] + other["width"] / 2.0
        if gap_start < other_mid_x < gap_end and _intervals_overlap(
            band_top, band_bottom, other["y"], other["y"] + other["height"], min_overlap=1
        ):
            return None

    return left_comp, right_comp


def _classify_horizontal_arrow(roi: np.ndarray) -> tuple[str | None, float, str | None]:
    """Classify a horizontal connector ROI as 'left', 'right', or ambiguous (None)."""
    h, w = roi.shape
    if w < 30 or h <= 0:
        return None, 0.0, "connector ROI too small for direction analysis"

    mid = roi[:, int(0.30 * w) : int(0.70 * w)]
    mid_spans = [
        int(np.ptp(np.where(mid[:, col])[0]) + 1)
        for col in range(mid.shape[1])
        if mid[:, col].any()
    ]
    if not mid_spans:
        return None, 0.0, "connector shaft is discontinuous"

    shaft_span = float(np.median(mid_spans))
    tip_len = min(max(16, int(1.5 * h)), w // 3)
    if tip_len < 6:
        return None, 0.0, "connector tip window too narrow"

    def end_metrics(sub: np.ndarray) -> tuple[int, int]:
        rows = np.where(sub.any(axis=1))[0]
        span = int(np.ptp(rows) + 1) if len(rows) else 0
        mass = int(sub.sum())
        return span, mass

    left_span, left_mass = end_metrics(roi[:, :tip_len])
    right_span, right_mass = end_metrics(roi[:, -tip_len:])

    flare_threshold = max(shaft_span + min(6, max(3, w * .025)), 2.0 * shaft_span)
    left_flares = left_span >= flare_threshold
    right_flares = right_span >= flare_threshold

    if left_flares and right_flares:
        return None, 0.0, "arrowheads detected on both ends (bidirectional/ambiguous)"
    if not left_flares and not right_flares:
        return None, 0.0, "missing arrowhead on both ends"

    if right_flares:
        direction = "right"
        head_span, tail_span = right_span, left_span
        head_mass, tail_mass = right_mass, left_mass
    else:
        direction = "left"
        head_span, tail_span = left_span, right_span
        head_mass, tail_mass = left_mass, right_mass

    if head_mass <= tail_mass:
        return None, 0.0, "ambiguous arrowhead pixel mass"

    col_coverage = float(roi.any(axis=0).mean())
    span_clearance = max(0.0, min(1.0, 1.0 - (tail_span / max(float(head_span), 1.0))))
    mass_asymmetry = max(0.0, min(1.0, (head_mass - tail_mass) / max(float(head_mass), 1.0)))
    confidence = round(
        max(0.0, min(1.0, 0.55 * span_clearance + 0.25 * mass_asymmetry + 0.20 * col_coverage)),
        4,
    )
    return direction, confidence, None


def detect_arrows(
    image: np.ndarray,
    rectangles: list[dict[str, int]],
) -> dict[str, object]:
    """Detect horizontal connector arrows between component rectangles and resolve direction.

    Masks detected component rectangles, locates continuous horizontal connectors
    bridging adjacent component pairs, distinguishes arrowhead vs. plain shaft ends
    using pixel geometry, and returns resolved ``connections`` plus ``warnings`` for
    ambiguous or missing-arrowhead connectors.
    """
    gray = _to_grayscale(image)
    components = _assign_component_ids(rectangles)
    if len(components) < 2:
        return {"connections": [], "warnings": []}

    _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    masked = binary.copy()
    for comp in components:
        rx, ry, rw, rh = comp["x"], comp["y"], comp["width"], comp["height"]
        # When a shaft touches a box, only its inner contour may survive.
        # Remove adjacent columns only with near-full-height stroke evidence.
        limit = min(8, max(2, rh // 16))
        left, right = rx, rx + rw
        for _ in range(limit):
            if left <= 0 or np.count_nonzero(binary[ry:ry+rh, left-1]) < .85 * rh:
                break
            left -= 1
        for _ in range(limit):
            if right >= gray.shape[1] or np.count_nonzero(binary[ry:ry+rh, right]) < .85 * rh:
                break
            right += 1
        masked[ry : ry + rh, left:right] = 0

    # Bridge tiny anti-aliasing gaps only for contour grouping; measure geometry on un-morphed pixels.
    # Small boxes leave narrower clearances between arrowheads and strokes.
    bridge = int(np.clip(round(min(c["height"] for c in components) / 40), 1, 5)) | 1
    closed = cv2.morphologyEx(masked, cv2.MORPH_CLOSE, np.ones((1, bridge), np.uint8))
    contours, _ = cv2.findContours(closed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    connections: list[dict[str, object]] = []
    warnings: list[str] = []

    for contour in contours:
        cx, cy, cw, ch = cv2.boundingRect(contour)
        if cw < 40 or cw < 2.5 * max(ch, 1):
            continue

        roi = masked[cy : cy + ch, cx : cx + cw] > 0
        if float(roi.any(axis=0).mean()) < 0.80:
            continue

        pair = _find_bridged_pair((cx, cy, cw, ch), components)
        if pair is None:
            continue
        left_comp, right_comp = pair

        direction, confidence, issue = _classify_horizontal_arrow(roi)
        if direction is None:
            warnings.append(
                f"Ambiguous connector between {left_comp['id']} and {right_comp['id']} "
                f"at (x={cx}, y={cy}, width={cw}, height={ch}): {issue}."
            )
            continue

        source_comp, target_comp = (left_comp, right_comp) if direction == "right" else (right_comp, left_comp)
        connections.append(
            {
                "source_id": source_comp["id"],
                "target_id": target_comp["id"],
                "direction": direction,
                "bbox": {"x": int(cx), "y": int(cy), "width": int(cw), "height": int(ch)},
                "confidence": confidence,
                "_sort": (source_comp["order"], target_comp["order"], int(cy), int(cx)),
            }
        )

    connections.sort(key=lambda item: item["_sort"])
    for item in connections:
        item.pop("_sort", None)

    return {"connections": connections, "warnings": warnings}


def _is_c_type_token(token: str) -> bool:
    """Return True if token looks like a valid C/C++ scalar or *_t typedef."""
    cleaned = token.strip()
    if not cleaned:
        return False
    lower = cleaned.lower()
    if lower in _SINGLE_WORD_C_TYPES:
        return True
    return bool(_C_TYPE_PATTERN.match(cleaned))


def _normalize_ocr_confidence(
    accepted_words: list[dict[str, object]],
    total_considered: int | None = None,
) -> float | None:
    """Normalize OCR word confidences from 0..100 to 0..1 over accepted words only.

    Invalid or discarded tokens are excluded so they cannot inflate the score;
    if ``total_considered`` exceeds the accepted count, the score is scaled by the
    accepted-token ratio. Returns ``None`` when no valid numeric confidence exists.
    """
    values: list[float] = []
    for word in accepted_words:
        value = parse_confidence(word.get("conf"))
        if value is not None:
            values.append(value)
    if not values:
        return None
    mean_pct = sum(values) / len(values)
    ratio = 1.0
    if total_considered and total_considered > len(accepted_words):
        ratio = len(accepted_words) / float(total_considered)
    return round(max(0.0, min(1.0, (mean_pct / 100.0) * ratio)), 4)


def preprocess_connector_crop(
    crop: np.ndarray,
    scale: int = 2,
    pad: int = 20,
    method: str = "otsu",
) -> np.ndarray:
    """Upscale a connector text crop, convert to grayscale, apply thresholding, and pad.

    Supported ``method`` values: ``"otsu"``, ``"adaptive"``, ``"gray"``, ``"inv_otsu"``.
    """
    upscaled = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    gray = _to_grayscale(upscaled)
    border_val = 255
    if method == "gray":
        processed = gray
    elif method == "adaptive":
        processed = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
        )
    elif method == "inv_otsu":
        _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        processed = cv2.bitwise_not(otsu)
        border_val = 0
    elif method == "otsu":
        _, processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    else:
        raise ValueError(f"Unsupported preprocessing method: {method!r}")
    return cv2.copyMakeBorder(processed, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=border_val)


def _count_text_bands(gray: np.ndarray) -> int:
    """Count distinct horizontal text bands in a grayscale crop."""
    row_has_ink = (gray < 200).any(axis=1)
    bands = 0
    in_band = False
    for active in row_has_ink:
        if active and not in_band:
            bands += 1
            in_band = True
        elif not active:
            in_band = False
    return bands


def extract_connector_ocr_words(
    image: np.ndarray,
    connections: list[dict[str, object]],
    lang: str = "eng",
    scale: int = 2,
    pad: int = 20,
) -> list[dict[str, object]]:
    """Run local Tesseract OCR on preprocessed above/below connector sub-crops.

    Splits each connector corridor above and below the arrow shaft so shaft/arrowhead
    pixels do not collide with text, upscales and Otsu-thresholds each crop, chooses
    ``--psm 7`` for single-line bands or ``--psm 6`` for multi-line bands, and maps
    word bounding boxes back into original image coordinates.
    """
    if not connections:
        return []

    tesseract_cmd = resolve_tesseract_cmd()
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    img_h, img_w = image.shape[:2]
    extracted: list[dict[str, object]] = []

    for conn in connections:
        bbox = conn["bbox"]
        x0 = max(0, int(bbox["x"]))
        x1 = min(img_w, int(bbox["x"]) + int(bbox["width"]))
        arrow_y0 = max(0, int(bbox["y"]))
        arrow_y1 = min(img_h, int(bbox["y"]) + int(bbox["height"]))
        v_margin = max(80, int(2.5 * int(bbox["height"])))
        band_y0 = max(0, arrow_y0 - v_margin)
        band_y1 = min(img_h, arrow_y1 + v_margin)

        sub_regions = [
            (x0, band_y0, x1, arrow_y0),
            (x0, arrow_y1, x1, band_y1),
        ]

        for sx0, sy0, sx1, sy1 in sub_regions:
            if sx1 <= sx0 or sy1 <= sy0:
                continue
            sub = image[sy0:sy1, sx0:sx1]
            sub_gray = _to_grayscale(sub)
            if not (sub_gray < 200).any():
                continue

            band_count = _count_text_bands(sub_gray)
            psm = 7 if band_count <= 1 else 6
            preprocessed = preprocess_connector_crop(sub, scale=scale, pad=pad)
            rgb = cv2.cvtColor(preprocessed, cv2.COLOR_GRAY2RGB)
            data = pytesseract.image_to_data(
                rgb,
                lang=lang,
                config=f"--psm {psm}",
                output_type=Output.DICT,
            )

            count = len(data.get("text", []))
            for idx in range(count):
                token = str(data["text"][idx]).strip()
                if not token:
                    continue
                conf = parse_confidence(data["conf"][idx])
                if conf is None:
                    continue
                left = sx0 + max(0, round((int(data["left"][idx]) - pad) / scale))
                top = sy0 + max(0, round((int(data["top"][idx]) - pad) / scale))
                width = max(1, round(int(data["width"][idx]) / scale))
                height = max(1, round(int(data["height"][idx]) / scale))
                extracted.append(
                    {
                        "text": token,
                        "conf": conf,
                        "bbox": (int(left), int(top), int(width), int(height)),
                    }
                )

    return extracted


def _extract_protocol(text: str) -> str:
    """Extract a supported protocol token from text, defaulting to UNKNOWN."""
    parts = [part.upper() for part in re.split(r"[^A-Za-z0-9]+", text) if part]
    for proto in VALID_PROTOCOLS:
        if proto in parts:
            return proto
    return "UNKNOWN"


def _is_clean_c_type_token(token: str) -> bool:
    """Return True if token is a valid C/C++ type without stdint-like glyph corruption."""
    return _is_c_type_token(token) and not tech.suspect(token.strip())


def _union_bbox(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    """Return the enclosing (left, top, width, height) bounding box for two boxes."""
    left = min(a[0], b[0])
    top = min(a[1], b[1])
    right = max(a[0] + a[2], b[0] + b[2])
    bottom = max(a[1] + a[3], b[1] + b[3])
    return (left, top, right - left, bottom - top)


def _conservative_pair_conf(left_conf: object, right_conf: object) -> float | None:
    """Return the weaker valid numeric confidence of two fragments, or None."""
    vals = [c for raw in (left_conf, right_conf) if (c := parse_confidence(raw)) is not None]
    return min(vals) if len(vals) == 2 else (vals[0] if vals else None)


def reconstruct_line_tokens(
    line_words: list[dict[str, object]],
    min_fragment_conf: float = 70.0,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Reconstruct adjacent C/C++ type fragments on a line when geometry and syntax agree.

    Preserves the caller's original ``line_words`` untouched and returns
    ``(effective_words, provenance)`` where ``provenance`` records both accepted
    reconstructions and uncertain/ambiguous fragment candidates.
    """
    if len(line_words) < 2:
        return list(line_words), []

    effective: list[dict[str, object]] = []
    provenance: list[dict[str, object]] = []
    idx = 0

    while idx < len(line_words):
        if idx + 1 < len(line_words):
            left = line_words[idx]
            right = line_words[idx + 1]
            l_tok = str(left["text"]).strip(",;")
            r_tok = str(right["text"]).strip(",;")

            split_int = (idx == 0 and l_tok == "int" and tech.WIDTH.fullmatch(l_tok + r_tok)
                         and tech.aligned(left, right))
            if split_int or (l_tok and r_tok and not _is_c_type_token(l_tok) and not _is_c_type_token(r_tok)):
                lx, ly, lw, lh = _word_bbox(left)
                rx, ry, rw, rh = _word_bbox(right)
                gap = rx - (lx + lw)
                v_overlap = min(ly + lh, ry + rh) - max(ly, ry)
                max_gap = max(14, int(0.65 * max(lh, rh)))

                if -2 <= gap <= max_gap and v_overlap >= 0.4 * min(lh, rh):
                    combined = f"{l_tok}{r_tok}"
                    pair_conf = _conservative_pair_conf(left.get("conf"), right.get("conf"))
                    union_box = _union_bbox((lx, ly, lw, lh), (rx, ry, rw, rh))
                    sources = [
                        {"text": str(left["text"]), "conf": left.get("conf"), "bbox": left["bbox"]},
                        {"text": str(right["text"]), "conf": right.get("conf"), "bbox": right["bbox"]},
                    ]

                    # Allow a split field only at an explicit underscore seam after a type.
                    field_seam = (bool(effective) and _is_clean_c_type_token(effective[0]["text"])
                                  and (r_tok.startswith("_") or l_tok.endswith("_"))
                                  and gap <= 0.28 * max(lh, rh)
                                  and abs(ly + lh - ry - rh) <= 0.35 * max(lh, rh)
                                  and bool(_C_IDENT_PATTERN.fullmatch(combined)))
                    if (field_seam or _is_clean_c_type_token(combined)) and (
                        pair_conf is None or pair_conf >= min_fragment_conf
                    ):
                        merged = {
                            "text": combined,
                            "conf": pair_conf,
                            "bbox": union_box,
                            "reconstructed_from": sources,
                        }
                        effective.append(merged)
                        provenance.append(
                            {
                                "text": combined,
                                "status": "accepted",
                                "reason": "split field" if field_seam else "adjacent fragments form valid C/C++ type",
                                "conf": pair_conf,
                                "bbox": union_box,
                                "reconstructed_from": sources,
                            }
                        )
                        idx += 2
                        continue

                    if _is_c_type_token(combined) or (
                        r_tok.endswith("_t") and _GARBLED_T_SUFFIX_PATTERN.match(combined)
                    ):
                        provenance.append(
                            {
                                "text": combined,
                                "status": "uncertain",
                                "reason": "ambiguous glyph/low-confidence fragments; keeping data_type null",
                                "conf": pair_conf,
                                "bbox": union_box,
                                "reconstructed_from": sources,
                            }
                        )

        effective.append(line_words[idx])
        idx += 1

    return effective, provenance


def _parse_type_and_fields_line(line_text: str) -> tuple[str | None, list[str], bool] | None:
    """Parse a C/C++ type-and-field line.

    Returns ``(data_type, fields, is_uncertain_type)`` or ``None`` if the line does
    not look like a type/field declaration.
    """
    raw_tokens = [tok.strip(",;") for tok in line_text.split() if tok.strip(",;")]
    if not raw_tokens:
        return None

    idx = 0
    type_parts: list[str] = []
    while idx < len(raw_tokens) and raw_tokens[idx].lower() in _C_TYPE_QUALIFIERS:
        type_parts.append(raw_tokens[idx])
        idx += 1

    if idx < len(raw_tokens) and _is_clean_c_type_token(raw_tokens[idx]):
        type_parts.append(raw_tokens[idx])
        idx += 1
        # Handle multi-word forms like 'long long' or 'long int'.
        while idx < len(raw_tokens) and raw_tokens[idx].lower() in {"int", "long", "double"}:
            type_parts.append(raw_tokens[idx])
            idx += 1
        data_type = " ".join(type_parts)
        fields = [
            tok for tok in raw_tokens[idx:] if _C_IDENT_PATTERN.match(tok) and not _is_c_type_token(tok)
        ]
        return data_type, fields, False

    if type_parts:
        return None

    # Handle OCR-corrupted '*_t' type tokens (e.g., 'uintl 6_t speed' or 'uinti6_t speed') without guessing the type.
    for pos, tok in enumerate(raw_tokens):
        if tech.suspect(tok) or (_GARBLED_T_SUFFIX_PATTERN.match(tok) and not _is_clean_c_type_token(tok)):
            trailing_fields = [
                cand
                for cand in raw_tokens[pos + 1 :]
                if _C_IDENT_PATTERN.match(cand) and not _is_c_type_token(cand)
            ]
            return None, trailing_fields, True

    return None


def _read_line(gray: np.ndarray, psm: int = 7) -> tuple[str, float]:
    """Keep the weakest word confidence. No whitelist forcing a damaged glyph."""
    padded = cv2.copyMakeBorder(gray, 15, 15, 15, 15, cv2.BORDER_CONSTANT, value=255)
    data = pytesseract.image_to_data(padded, lang="eng", config=f"--psm {psm}", timeout=4, output_type=Output.DICT)
    tokens = [(word.strip(), parse_confidence(conf)) for word, conf in zip(data["text"], data["conf"])
              if word.strip()]
    return " ".join(word for word, _ in tokens), min((c or 0 for _, c in tokens), default=0)


def _component_reading(image: np.ndarray, box: dict) -> tuple[str, float]:
    """Exclude the rectangle stroke and read a single interior label."""
    x, y, w, h = (box[key] for key in ("x", "y", "width", "height"))
    inset = min(8, max(4, min(w, h) // 20))
    return _read_line(_to_grayscale(image[y + inset:y + h - inset, x + inset:x + w - inset]))


def _review_labels(image: np.ndarray, components: list[dict], warnings: list[str]) -> None:
    gray = _to_grayscale(image) if image is not None else None
    remaining = 12  # Bound extra label OCR work on dense pages.
    for component in components:
        lines = component["lines"]
        if not remaining:
            warnings.append("Component retry limit reached. Review remaining labels.")
            break
        if not lines:
            remaining -= 1
            text, confidence = _component_reading(image, component)
            if confidence >= 85 and any(c.isalnum() for c in text):
                lines.append({"text": text, "words": []})
                warnings.append(f"Review crop-only component reading {text!r}.")
            continue
        remaining, decision = label_ocr.resolve(gray, component, _read_line, remaining)
        if decision is not None:
            if decision:
                warnings.append(decision)
            continue
        if len(lines) != 1 or not remaining:
            continue
        line = lines[0]
        weakest = min(float(w["conf"]) for w in line["words"])
        if weakest >= 85:
            continue
        remaining -= 1
        proposed, confidence = _component_reading(image, component)
        original = line["text"]
        # Allow spacing-only changes or removal of a duplicated OCR character.
        compact = original.replace(" ", "")
        candidate = proposed.replace(" ", "")
        same = compact == candidate
        duplicate = any(compact[:i] + compact[i + 1:] == candidate
                        for i in range(1, len(compact)) if compact[i] == compact[i - 1])
        if max(85, weakest + 5) <= confidence <= 100 and (same or duplicate):
            line["text"] = proposed
        elif (remaining and weakest < 60 and confidence >= 90 and len(proposed) >= 6
              and original[:-1] == proposed and original[-1].islower()
              and all(token.isalpha() for token in original.split())):
            # A weak trailing letter may be a border artifact. Require a second
            # segmentation to agree, and preserve both readings for review.
            x, y, w, h = (component[k] for k in ("x", "y", "width", "height"))
            margin = min(10, min(w, h) // 8)
            crop = image[y+margin:y+h-margin, x+margin:x+w-margin]
            remaining -= 1
            other, score = _read_line(_to_grayscale(crop), psm=6)
            if other == proposed and score >= 90:
                line["text"] = proposed
            warnings.append(f"Review conflicting label readings {original!r} and {proposed!r}.")
        elif proposed != original or min(weakest, confidence) < 75:
            warnings.append(f"Review component label {original!r}: uncertain crop reading {proposed!r}.")


def _width_crop(image: np.ndarray, bbox: tuple[int, int, int, int], prefix: str,
                width_chars: str) -> np.ndarray | None:
    """Segment tall glyphs, excluding i dots and underscores, before reading the numeric run."""
    x, y, w, h = bbox
    gray = _to_grayscale(image[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3])
    stats = cv2.connectedComponentsWithStats((gray < 160).astype(np.uint8))[2][1:]
    glyphs = sorted((int(left), int(left + width)) for left, _, width, height, _ in stats
                    if height >= 0.4 * h)
    if len(glyphs) != len(prefix) + len(width_chars) + 1:
        return None
    digits = glyphs[len(prefix):-1]
    left, right = digits[0][0], digits[-1][1]
    if left < glyphs[len(prefix) - 1][1] or right > glyphs[-1][0]:
        return None
    return gray[:, left:right]


def _agree_width(observed: str, readings: list[tuple[str, float]]) -> str | None:
    """Require two matching OCR passes and preserve every previously legible digit."""
    if len(readings) != 2 or len({text for text, _ in readings}) != 1:
        return None
    digits = readings[0][0]
    if digits not in {"8", "16", "32", "64"} or len(digits) != len(observed):
        return None
    if any(not 60 <= conf <= 100 for _, conf in readings):
        return None
    if any(c.isdigit() and c != d for c, d in zip(observed, digits)):
        return None
    return digits


def _retry_type(image: np.ndarray, words: list[dict], budget: tech.Budget | None = None) -> list[dict]:
    """Retry only a damaged fixed-width type at the beginning of a metadata line."""
    for count in (1, 2):
        if len(words) < count:
            break
        parts = words[:count]
        token = "".join(str(w["text"]) for w in parts)
        match = re.fullmatch(r"(u?int)([a-zA-Z][0-9])_t", token)
        if not match:
            continue
        bbox = _word_bbox(parts[0])
        if count == 2:
            second = _word_bbox(parts[1])
            if second[0] - bbox[0] - bbox[2] > max(14, 0.65 * bbox[3]):
                break
            bbox = _union_bbox(bbox, second)
        prefix, observed = match.groups()
        crop = _width_crop(image, bbox, prefix, observed)
        if crop is None:
            break
        enlarged = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        if budget is not None:
            if budget.remaining < 2:
                break
            budget.remaining -= 2
        readings = [_read_line(crop), _read_line(enlarged, psm=13)]
        digits = _agree_width(observed, readings)
        if digits:
            recovered = {"text": f"{prefix}{digits}_t", "bbox": bbox,
                         "conf": min(c for _, c in readings)}
            return [recovered, *words[count:]]
    return words


def parse_interface_text(
    connections: list[dict[str, object]],
    words: list[dict[str, object]],
    rectangles: list[dict[str, int]] | None = None,
    *, image: np.ndarray | None = None,
) -> list[dict[str, object]]:
    """Associate OCR words with detected connectors and parse interface metadata.

    Extracts protocol (``CAN``, ``UART``, ``JTAG``, ``INTERNAL``, or ``UNKNOWN``),
    interface name, C/C++ data type, field names, normalized OCR confidence (0..1),
    preserved raw OCR words grouped into lines, and completeness warnings.
    """
    if not connections:
        return []

    conn_boxes: list[dict[str, int]] = []
    for conn in connections:
        bbox = conn["bbox"]
        conn_boxes.append(
            {
                "x": int(bbox["x"]),
                "y": int(bbox["y"]),
                "width": int(bbox["width"]),
                "height": int(bbox["height"]),
            }
        )

    assigned_words: list[list[dict[str, object]]] = [[] for _ in connections]
    discarded_notes: list[list[str]] = [[] for _ in connections]
    discarded_counts: list[int] = [0 for _ in connections]

    for word in words:
        token = str(word.get("text", "")).strip()
        if not token:
            continue
        left, top, width, height = _word_bbox(word)
        cx = left + width / 2.0
        cy = top + height / 2.0

        # Exclude words inside component rectangles so component labels never leak into connectors.
        if rectangles and any(_point_in_rectangle(cx, cy, rect) for rect in rectangles):
            continue

        best_idx: int | None = None
        best_dist: float | None = None
        for idx, cbox in enumerate(conn_boxes):
            x0 = cbox["x"] - 4
            x1 = cbox["x"] + cbox["width"] + 4
            v_margin = max(80, int(2.5 * cbox["height"]))
            y0 = cbox["y"] - v_margin
            y1 = cbox["y"] + cbox["height"] + v_margin
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                arrow_cy = cbox["y"] + cbox["height"] / 2.0
                dist = abs(cy - arrow_cy)
                if best_dist is None or dist < best_dist:
                    best_idx = idx
                    best_dist = dist

        if best_idx is None:
            continue

        # Skip pure line-art/arrow symbols (e.g., '|<---_|', ')').
        if not _ALNUM_PATTERN.search(token):
            discarded_counts[best_idx] += 1
            continue

        # Discard zero-confidence OCR tokens whose bbox collides vertically across the arrow shaft.
        cbox = conn_boxes[best_idx]
        overlaps_shaft = top < cbox["y"] and (top + height) > (cbox["y"] + cbox["height"])
        raw_conf = word.get("conf")
        try:
            conf_val = float(raw_conf) if raw_conf is not None else None
        except (TypeError, ValueError):
            conf_val = None
        if conf_val == 0.0 and overlaps_shaft:
            discarded_counts[best_idx] += 1
            discarded_notes[best_idx].append(
                f"Ignored zero-confidence arrow-collision OCR token {token!r}."
            )
            continue

        assigned_words[best_idx].append(word)

    budget = tech.Budget()
    parsed_interfaces: list[dict[str, object]] = []
    for idx, (conn, conn_words) in enumerate(zip(connections, assigned_words)):
        lines = _group_words_into_lines(conn_words)
        warnings: list[str] = list(discarded_notes[idx])

        name_lines: list[str] = []
        data_type: str | None = None
        fields: list[str] = []
        unparsed_metadata_lines: list[str] = []
        valid_words: list[dict[str, object]] = []
        invalid_word_count = discarded_counts[idx]
        reconstructed_tokens: list[dict[str, object]] = []
        token_provenance: list[dict[str, object]] = []

        for line in lines:
            line_text = str(line["text"]).strip()
            if not line_text:
                continue
            raw_line_words = list(line["words"])
            candidates = raw_line_words
            if image is not None and _word_bbox(raw_line_words[0])[1] > conn_boxes[idx]["y"]:
                try:
                    candidates = tech.confirm_fragments(image, raw_line_words, budget)
                    candidates = _retry_type(image, candidates, budget)
                    candidates = tech.verify(image, candidates, " ".join(name_lines), budget, warnings)
                except (RuntimeError, TesseractNotFoundError, OSError):
                    warnings.append("Type retry unavailable; review metadata.")
            elif image is not None and len(raw_line_words) > 1:
                candidates = tech.verify_name(image, raw_line_words, budget, warnings)
            effective_words, line_prov = reconstruct_line_tokens(candidates)
            token_provenance.extend(line_prov)
            for prov in line_prov:
                if prov["status"] == "accepted":
                    reconstructed_tokens.append(prov)
                else:
                    src_texts = [str(s["text"]) for s in prov["reconstructed_from"]]
                    warnings.append(
                        f"Uncertain fragmented type candidate {prov['text']!r} from tokens {src_texts} "
                        f"for connector {conn['source_id']} -> {conn['target_id']}; keeping data_type null."
                    )

            effective_text = " ".join(str(w["text"]).strip() for w in effective_words)
            parsed_meta = _parse_type_and_fields_line(effective_text)
            if (parsed_meta is None and name_lines and image is not None
                    and _word_bbox(raw_line_words[0])[1] > conn_boxes[idx]["y"]):
                recovered = tech.unknown_fields(image, effective_words, budget)
                if recovered:
                    parsed_meta = None, recovered, True
            if parsed_meta is not None and data_type is None and not fields:
                parsed_type, parsed_fields, is_uncertain_type = parsed_meta
                if not is_uncertain_type:
                    data_type = parsed_type
                    fields = parsed_fields
                    valid_words.extend(effective_words)
                else:
                    fields = parsed_fields
                    unparsed_tokens = [
                        str(w["text"]) for w in effective_words if str(w["text"]).strip(",;") not in parsed_fields
                    ]
                    unparsed_metadata_lines.append(" ".join(unparsed_tokens) if unparsed_tokens else effective_text)
                    valid_words.extend(
                        w for w in effective_words if str(w["text"]).strip(",;") in parsed_fields
                    )
                    invalid_word_count += len(unparsed_tokens)
            else:
                # If this line sits below the arrow center and could not be parsed as a valid type,
                # treat it as unparsed metadata rather than part of the interface name.
                avg_cy = sum(_word_bbox(w)[1] + _word_bbox(w)[3] / 2.0 for w in raw_line_words) / len(raw_line_words)
                arrow_cy = conn_boxes[idx]["y"] + conn_boxes[idx]["height"] / 2.0
                if avg_cy > arrow_cy and name_lines:
                    unparsed_metadata_lines.append(effective_text)
                    invalid_word_count += len(raw_line_words)
                else:
                    name_lines.append(effective_text)
                    valid_words.extend(effective_words)

        name: str | None = " ".join(name_lines) if name_lines else None
        protocol = _extract_protocol(name or "")
        if protocol == "UNKNOWN" and lines:
            protocol = _extract_protocol(" ".join(str(line["text"]) for line in lines))

        if name is None:
            warnings.append(
                f"Missing interface name for connector {conn['source_id']} -> {conn['target_id']}."
            )
        if protocol == "UNKNOWN":
            warnings.append(
                f"Unknown or missing protocol for connector {conn['source_id']} -> {conn['target_id']}."
            )
        if data_type is None:
            detail = f" (unparsed text: {'; '.join(unparsed_metadata_lines)})" if unparsed_metadata_lines else ""
            warnings.append(
                f"Unknown or missing data type for connector {conn['source_id']} -> {conn['target_id']}{detail}."
            )
        if not fields and not any("field withheld" in w for w in warnings):
            warnings.append(
                f"No field names identified for connector {conn['source_id']} -> {conn['target_id']}."
            )

        confidence = _normalize_ocr_confidence(
            valid_words,
            total_considered=len(valid_words) + invalid_word_count,
        )
        if confidence is None:
            warnings.append(
                f"OCR confidence unavailable for connector {conn['source_id']} -> {conn['target_id']}."
            )
        elif image is not None:
            technical = [parse_confidence(w.get("conf")) for w in valid_words
                         if _word_bbox(w)[1] > conn_boxes[idx]["y"]]
            if technical:
                confidence = min(confidence, min(c or 0 for c in technical) / 100)
            # Missing optional metadata alone does not invalidate measured OCR.
            if unparsed_metadata_lines or any("withheld" in w for w in warnings):
                confidence = None
        parsed_interfaces.append(
            {
                "source_id": conn["source_id"],
                "target_id": conn["target_id"],
                "direction": conn.get("direction"),
                "bbox": dict(conn_boxes[idx]),
                "name": name,
                "protocol": protocol,
                "data_type": data_type,
                "fields": fields,
                "confidence": confidence,
                "lines": lines,
                "reconstructed_tokens": reconstructed_tokens,
                "token_provenance": token_provenance,
                "warnings": warnings,
            }
        )

    return parsed_interfaces


def _clip_text(value: str, max_len: int = 500) -> str:
    """Trim and bound a string to satisfy the shared Text length limit."""
    cleaned = value.strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def assemble_architecture(
    labeled_components: list[dict[str, object]],
    arrow_result: dict[str, object],
    parsed_interfaces: list[dict[str, object]],
) -> Architecture:
    """Assemble T2 vision and OCR outputs into a validated shared ``Architecture``.

    Orders components deterministically by visual row then column (``C1``, ``C2``, ...),
    numbers interfaces ``I1``, ``I2``, ... by source order then target order and name,
    preserves unresolved ``data_type`` as ``None``, aggregates warnings, and validates
    via ``Architecture.model_validate``.
    """
    ordered_rects = _assign_component_ids(
        [
            {
                "x": int(comp["x"]),
                "y": int(comp["y"]),
                "width": int(comp["width"]),
                "height": int(comp["height"]),
            }
            for comp in labeled_components
        ]
    )

    # Map original component geometry back to its labeled lines.
    rect_to_labeled: dict[tuple[int, int, int, int], dict[str, object]] = {
        (int(c["x"]), int(c["y"]), int(c["width"]), int(c["height"])): c
        for c in labeled_components
    }

    warnings: list[str] = []
    seen_warnings: set[str] = set()

    def add_warning(msg: str) -> None:
        clipped = _clip_text(msg)
        if clipped and clipped not in seen_warnings:
            seen_warnings.add(clipped)
            warnings.append(clipped)

    for w in arrow_result.get("warnings", []):
        add_warning(str(w))

    components: list[Component] = []
    comp_order: dict[str, int] = {}
    for rect in ordered_rects:
        comp_id = str(rect["id"])
        comp_order[comp_id] = int(rect["order"])
        key = (int(rect["x"]), int(rect["y"]), int(rect["width"]), int(rect["height"]))
        src_comp = rect_to_labeled.get(key, {})
        lines = src_comp.get("lines", [])
        raw_name = " ".join(str(line.get("text", "")).strip() for line in lines).strip()
        if not raw_name:
            raw_name = f"Component {comp_id}"
            add_warning(f"Missing OCR label for component {comp_id}; using placeholder name.")
        components.append(Component(id=comp_id, name=_clip_text(raw_name)))

    if not components:
        add_warning("No component rectangles detected in diagram.")

    sortable_ifaces: list[tuple[tuple[int, int, str], dict[str, object]]] = []
    for iface in parsed_interfaces:
        source_id = str(iface["source_id"])
        target_id = str(iface["target_id"])
        raw_name = iface.get("name")
        iface_name = str(raw_name).strip() if raw_name is not None else ""
        if not iface_name:
            iface_name = f"{source_id} -> {target_id}"

        sort_key = (
            comp_order.get(source_id, 10**6),
            comp_order.get(target_id, 10**6),
            iface_name.lower(),
        )
        sortable_ifaces.append((sort_key, {**iface, "_resolved_name": _clip_text(iface_name)}))

    sortable_ifaces.sort(key=lambda item: item[0])

    interfaces: list[Interface] = []
    for idx, (_, iface) in enumerate(sortable_ifaces, start=1):
        for warning in iface.get("warnings", []):
            add_warning(f"I{idx}: {warning}")
        data_type_val = iface.get("data_type")
        resolved_type = _clip_text(str(data_type_val)) if data_type_val is not None else None
        raw_fields = [_clip_text(str(f)) for f in iface.get("fields", []) if str(f).strip()]
        raw_conf = iface.get("confidence")
        resolved_conf = float(raw_conf) if raw_conf is not None else None
        protocol_val = str(iface.get("protocol", "UNKNOWN"))
        if protocol_val not in (*VALID_PROTOCOLS, "UNKNOWN"):
            add_warning(f"Unsupported protocol {protocol_val!r} on I{idx}; defaulting to UNKNOWN.")
            protocol_val = "UNKNOWN"

        interfaces.append(
            Interface(
                id=f"I{idx}",
                name=str(iface["_resolved_name"]),
                source_id=str(iface["source_id"]),
                target_id=str(iface["target_id"]),
                protocol=protocol_val,
                data_type=resolved_type,
                fields=raw_fields,
                confidence=resolved_conf,
            )
        )

    payload = {
        "version": "1.0",
        "components": [c.model_dump() for c in components],
        "interfaces": [i.model_dump() for i in interfaces],
        "warnings": warnings,
    }
    return Architecture.model_validate(payload)


def extract_diagram_architecture(
    image: np.ndarray,
    words: list[dict[str, object]] | None = None,
) -> Architecture:
    """Run rectangle, label, arrow, and interface extraction and return ``Architecture``."""
    # Caller-supplied boxes and words already share the original coordinates.
    if words is None:
        image = prepare_image(image)
    rectangles = detect_rectangles(image)
    ocr_ready = False
    extra_warnings: list[str] = []
    if words is not None:
        component_words = words
        connector_words = words
    else:
        tesseract_cmd = resolve_tesseract_cmd()
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        component_words = []
        connector_words = []
        try:
            pytesseract.get_tesseract_version()
            languages = pytesseract.get_languages(config="")
            if "eng" in languages:
                component_words = extract_ocr_words(image, lang="eng")
                ocr_ready = True
                normalized, component_words = orient(
                    image, component_words, rectangles, extract_ocr_words, extra_warnings
                )
                if normalized is not image:
                    image = normalized
                    rectangles = detect_rectangles(image)
            else:
                extra_warnings.append("Local Tesseract OCR with 'eng' data is unavailable; text labels omitted.")
        except (TesseractNotFoundError, TesseractError, OSError) as exc:
            component_words = []
            connector_words = []
            extra_warnings.append(f"Local Tesseract OCR unavailable or failed ({exc}); text labels omitted.")

    ordered_boxes = _assign_component_ids(rectangles)
    arrow_result = detect_arrows(image, ordered_boxes)
    kept = refine(_to_grayscale(image), ordered_boxes, arrow_result["connections"], extra_warnings)
    if len(kept) != len(ordered_boxes):
        # Prevent rejected border ink from contaminating nearby connector OCR.
        image = image.copy()
        for box in ordered_boxes:
            if box not in kept:
                x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
                image[y:y+h, x:x+w] = 255
        ordered_boxes = _assign_component_ids(kept)
        arrow_result = detect_arrows(image, ordered_boxes)
    connections = list(arrow_result["connections"])
    if ocr_ready:
        try:
            connector_words = extract_connector_ocr_words(image, connections, lang="eng")
        except (TesseractError, TesseractNotFoundError, OSError):
            extra_warnings.append("Connector OCR failed. Review metadata.")
    labeled_components = associate_component_labels(ordered_boxes, component_words)
    if ocr_ready:
        try:
            _review_labels(image, labeled_components, extra_warnings)
        except (RuntimeError, TesseractNotFoundError, OSError):
            extra_warnings.append("Component retry unavailable; review labels.")
    parsed_interfaces = parse_interface_text(
        connections, connector_words, rectangles=ordered_boxes, image=image if words is None else None
    )

    merged_arrow_result = {
        "connections": connections,
        "warnings": [*arrow_result.get("warnings", []), *extra_warnings],
    }
    return assemble_architecture(labeled_components, merged_arrow_result, parsed_interfaces)


def render_pdf_page(
    content: bytes,
    *,
    dpi: int = 144,
    max_bytes: int = 5_000_000,
    max_pixels: int = 16_000_000,
) -> tuple[np.ndarray, list[str]]:
    """Render the first page of a PDF byte buffer into a BGR NumPy image.

    Returns ``(image_bgr, warnings)``. Rejects empty, oversized, corrupt,
    encrypted, zero-page, or oversized-dimension PDFs with ``ValueError``.
    """
    if dpi <= 0:
        raise ValueError("PDF render DPI must be positive.")
    if max_bytes <= 0 or max_pixels <= 0:
        raise ValueError("PDF byte and pixel limits must be positive.")
    if not isinstance(content, (bytes, bytearray)) or not content:
        raise ValueError("Empty PDF byte buffer.")
    raw_bytes = bytes(content)
    if len(raw_bytes) > max_bytes:
        raise ValueError(f"PDF size {len(raw_bytes)} exceeds limit of {max_bytes} bytes.")
    if b"%PDF-" not in raw_bytes[:1024]:
        raise ValueError("Input bytes do not appear to be a valid PDF.")

    warnings: list[str] = []
    try:
        with fitz.open(stream=raw_bytes, filetype="pdf") as doc:
            if not doc.is_pdf:
                raise ValueError("Input document is not a valid PDF.")
            if doc.needs_pass or doc.is_encrypted:
                raise ValueError("Encrypted or password-protected PDFs are not supported.")
            if doc.page_count < 1:
                raise ValueError("PDF contains no pages.")
            if doc.page_count > 1:
                warnings.append(
                    f"PDF contains {doc.page_count} pages; rendered page 1 only and ignored remaining {doc.page_count - 1} page(s)."
                )

            page = doc.load_page(0)
            rect = page.rect
            if (
                rect.is_empty
                or not math.isfinite(rect.width)
                or not math.isfinite(rect.height)
                or rect.width <= 0
                or rect.height <= 0
            ):
                raise ValueError("PDF page 1 has invalid or empty dimensions.")

            zoom = dpi / 72.0
            est_width = math.ceil(rect.width * zoom)
            est_height = math.ceil(rect.height * zoom)
            if est_width <= 0 or est_height <= 0:
                raise ValueError("PDF page 1 produced non-positive raster dimensions.")
            if est_width * est_height > max_pixels:
                raise ValueError(
                    f"Rendered PDF page dimensions ({est_width}x{est_height}) exceed pixel limit of {max_pixels}."
                )

            pix = page.get_pixmap(dpi=dpi, alpha=False)
            if pix.width <= 0 or pix.height <= 0 or pix.n != 3:
                raise ValueError("Rendered PDF pixmap has invalid dimensions or channel layout.")
            if pix.width * pix.height > max_pixels:
                raise ValueError(
                    f"Rendered PDF pixmap ({pix.width}x{pix.height}) exceeds pixel limit of {max_pixels}."
                )

            rgb = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR).copy()
            return bgr, warnings
    except ValueError:
        raise
    except (fitz.FileDataError, RuntimeError, OSError) as exc:
        raise ValueError(f"Unreadable or corrupt PDF: {exc}") from exc


def extract_pdf_architecture(content: bytes, *, dpi: int = 144) -> Architecture:
    """Render page 1 of a PDF diagram and extract a validated shared ``Architecture``."""
    image, pdf_warnings = render_pdf_page(content, dpi=dpi)
    arch = extract_diagram_architecture(image)
    if not pdf_warnings:
        return arch

    merged_warnings: list[str] = list(arch.warnings)
    seen = set(merged_warnings)
    for warning in pdf_warnings:
        clipped = _clip_text(warning)
        if clipped and clipped not in seen:
            seen.add(clipped)
            merged_warnings.append(clipped)

    payload = arch.model_dump()
    payload["warnings"] = merged_warnings
    return Architecture.model_validate(payload)
