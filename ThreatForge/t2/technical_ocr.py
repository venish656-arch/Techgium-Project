"""Request-local technical OCR. Preserve raw words, accept only corroborated changes."""
from dataclasses import dataclass
import re

import cv2
import numpy as np
import pytesseract

from t2.ocr_probe import parse_confidence


WIDTH = re.compile(r"u?int(?:8|16|32|64)_t")
IDENT = re.compile(r"[A-Za-z_]\w*", re.ASCII)


def suspect(text: str) -> bool:
    """A near-stdint spelling needs review. This is not a general typedef validator."""
    token = text.removesuffix("*")
    return bool(re.fullmatch(r"u?int[0-9ilI&|!]+_?t", token) and not WIDTH.fullmatch(token))


@dataclass(frozen=True)
class Reading:
    text: str
    confidence: float
    region: str


@dataclass
class Budget:
    remaining: int = 12

    def read(self, image: np.ndarray, words: list[dict], scale: int, region: str) -> list[Reading]:
        if self.remaining <= 0:
            return []
        boxes = [w["bbox"] for w in words]
        x = max(0, min(b[0] for b in boxes) - 4)
        y = max(0, min(b[1] for b in boxes) - 4)
        right = max(b[0] + b[2] for b in boxes) + 4
        bottom = max(b[1] + b[3] for b in boxes) + 4
        crop = image[y:bottom, x:right]
        if not crop.size or crop.size > 1_500_000 or not np.ptp(crop):
            return []
        if crop.ndim == 3:
            crop = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        if scale > 1:
            method = cv2.INTER_CUBIC if region == "line" else cv2.INTER_LANCZOS4
            crop = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=method)
        padded = cv2.copyMakeBorder(crop, 15, 15, 15, 15, cv2.BORDER_CONSTANT, value=255)
        self.remaining -= 1
        try:
            raw = pytesseract.image_to_data(padded, lang="eng", config="--psm 7",
                                           timeout=3, output_type=pytesseract.Output.DICT)
        except (RuntimeError, OSError):
            return []
        return [Reading(t.strip(), parse_confidence(c) or 0, region)
                for t, c in zip(raw["text"], raw["conf"]) if t.strip()]


def agree(readings: list[Reading]) -> Reading | None:
    """Require line and isolated token support. Rescalings never add a vote."""
    strong = [r for r in readings if 60 <= r.confidence <= 100]
    if len({r.text for r in strong}) != 1 or {r.region for r in strong} != {"line", "word"}:
        return None
    return min(strong, key=lambda r: r.confidence)


def near_label(field: str, label: str) -> bool:
    # Trigger verification only. The label is never a source for a replacement.
    return any(len(field) >= 4 and len(part) == len(field) and
               sum(a != b for a, b in zip(part.lower(), field.lower())) == 1
               for part in label.split())


def verify(image: np.ndarray, words: list[dict], label: str, budget: Budget,
           warnings: list[str]) -> list[dict]:
    """Normalize separators for comparisons only. Preserve the original OCR boxes."""
    result = list(words)
    token = words[0]["text"].strip(",;")
    damaged = suspect(token)
    check_field = (len(words) == 2 and (damaged or WIDTH.fullmatch(token) or token.endswith("_t"))
                   and (near_label(words[1]["text"], label)
                        or (parse_confidence(words[1].get("conf")) or 0) < 55))
    if len(words) < 2 or (not damaged and not check_field):
        return result

    lines = {}
    for index, needed in enumerate((damaged, check_field)):
        if not needed:
            continue
        original = words[index]["text"]
        readings = []
        for scale in (1, 2):
            if scale not in lines:
                lines[scale] = budget.read(image, words, scale, "line")
            line = lines[scale]
            isolated = budget.read(image, [words[index]], scale, "word")
            for source in ([line[index]] if len(line) == len(words) else [],
                           isolated if len(isolated) == 1 else []):
                for r in source:
                    if index == 0:
                        if WIDTH.fullmatch(r.text) and r.text.startswith("u") == token.startswith("u"):
                            readings.append(r)
                    elif IDENT.fullmatch(r.text):
                        readings.append(r)
            choice = agree(readings)
            if choice:
                break
        if choice and (not index or choice.text == original or
                       choice.confidence > (parse_confidence(words[index].get("conf")) or 0)):
            suffix = "*" if not index and token.endswith("*") else ""
            result[index] = dict(words[index], text=choice.text + suffix, conf=choice.confidence)
        elif index and (any(r.text != original for r in readings) or
                        (parse_confidence(words[index].get("conf")) or 0) < 55):
            warnings.append("Field recognition uncertain after crop review; field withheld.")
            result.pop()
    return result
