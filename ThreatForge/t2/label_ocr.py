"""Local component OCR evidence. No vocabulary or cross-request state."""
from difflib import SequenceMatcher

import cv2
import numpy as np

from t2.ocr_probe import parse_confidence


def distinct(words: list[dict]) -> list[dict]:
    """Suppress a repeated reading only at substantially the same location."""
    if any(isinstance(w['bbox'], dict) for w in words):
        return words
    result = []
    for word in words:
        x, y, w, h = word["bbox"]
        for prior in result:
            if prior["text"] != word["text"]:
                continue
            a, b, c, d = prior["bbox"]
            width = max(0, min(x + w, a + c) - max(x, a))
            height = max(0, min(y + h, b + d) - max(y, b))
            if width * height >= .85 * max(w * h, c * d):
                break
        else:
            result.append(word)
    return result


def interior(image: np.ndarray, box: dict) -> np.ndarray:
    """Exclude the outline but keep near-edge ink. Never reach outside the box."""
    x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
    margin = min(6, max(2, min(w, h) // 20), min(w, h) // 4)
    return image[max(0, y + margin):y + h - margin, max(0, x + margin):x + w - margin]


def overlay(mark: dict, words: list[dict]) -> bool:
    if mark["text"] not in (".", ":", "*") or (parse_confidence(mark["conf"]) or 0) >= 65:
        return False
    x, y, w, h = mark["bbox"]
    for other in words:
        a, b, c, d = other["bbox"]
        if (other["text"].isalnum() and a <= x + w / 2 <= a + c
                and b - .3 * d <= y <= b + .45 * d and h < .4 * d):
            return True
    return False


def resolve(image: np.ndarray, box: dict, read, budget: int) -> tuple[int, str | None]:
    """Return remaining attempts and an optional warning. Retain raw word records."""
    lines = box["lines"]
    words = [w for line in lines for w in line["words"]]
    if not words or not all("bbox" in w for w in words):
        return budget, None
    raw = " ".join(line["text"] for line in lines)
    clean = " ".join(w["text"] for w in words if not overlay(w, words))
    weak = min(parse_confidence(w["conf"]) or 0 for w in words)
    small = min(w["bbox"][3] for w in words) <= 18
    if clean == raw and (weak >= 85 or len(lines) > 1 or not raw.replace(" ", "").isalpha()):
        return budget, None
    crop = interior(image, box)
    if not budget or not crop.size or crop.size > 500_000:
        return budget, f"Review component {raw!r}. Crop verification unavailable."
    proposed, score = read(crop, psm=6)
    budget -= 1
    if clean != raw and clean == proposed and score >= 85:
        for line in lines:
            line["text"] = " ".join(w["text"] for w in line["words"] if not overlay(w, words))
        return budget, ""
    if len(lines) > 1 or clean != raw:
        return budget, f"Review possible overlapping punctuation in {raw!r}."
    if not budget or (proposed == raw and not small):
        if proposed == raw and score >= 85:
            return budget, ""
        return budget, None
    big = cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    alternate, strength = read(big, psm=6)
    budget -= 1
    if proposed == raw and small and alternate != raw and budget:
        # Recheck small print under a different segmentation and interpolation.
        proposed, score = read(cv2.resize(crop, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4))
        budget -= 1
    a, b = raw.replace(" ", ""), proposed.replace(" ", "")
    similar = SequenceMatcher(None, a.lower(), b.lower()).ratio() >= .8
    if (proposed == alternate and proposed != raw and b.isalpha() and similar
            and min(score, strength) >= max(90, weak + 6)
            and (len(a) == len(b) or len(words) > len(proposed.split()))):
        lines[0]["text"] = proposed
        return budget, ""
    return budget, None
