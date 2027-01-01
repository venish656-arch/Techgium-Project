"""Request-local page normalization and component evidence, in working pixels."""
import cv2
import numpy as np


def prepare_image(image):
    """Give small glyphs and shaft gaps more samples, within the decoder budget."""
    h, w = image.shape[:2]
    if min(h, w) < 240 and max(h, w) < 1600 and h*w <= 4_000_000:
        return cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    return image


def without_frames(boxes, shape):
    """Only suppress a page-sized enclosure around independent boxes.

    Inner and outer strokes of the same box are not independent children.
    """
    height, width = shape[:2]
    bounds = [tuple(q[k] for k in ("x", "y", "width", "height")) for q in boxes]
    for box in boxes:
        x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
        if w >= .75 * width and h >= .7 * height:
            children = [(i, j, a, b) for i, j, a, b in bounds
                        if x < i and y < j and i+a < x+w and j+b < y+h]
            if children and (min(i+a for i, j, a, b in children) <= max(i for i, j, a, b in children)
                             or min(j+b for i, j, a, b in children) <= max(j for i, j, a, b in children)):
                continue
        yield box


def refine(gray, boxes, connections, warnings):
    """Reject small blank outliers only. Keep isolated text and plausible peers."""
    linked = {e[k] for e in connections for k in ("source_id", "target_id")}
    peers = [b["width"] * b["height"] for b in boxes if b["id"] in linked]
    kept = []
    for box in boxes:
        x, y, w, h = (box[k] for k in ("x", "y", "width", "height"))
        if peers and box["id"] not in linked and w*h < .5 * min(peers):
            inset = max(4, min(w, h)//10)
            if not (gray[y+inset:y+h-inset, x+inset:x+w-inset] < 180).any():
                warnings.append(f"Review omitted small empty rectangle near ({x}, {y}).")
                continue
            warnings.append(f"Review isolated rectangle near ({x}, {y}): possible annotation.")
        kept.append(box)
    return kept


def _evidence(words):
    # Count reliable characters only in horizontal text, not rules or punctuation.
    good = sideways = total = 0
    for word in words:
        count = sum(c.isalnum() for c in word["text"])
        if count < 2:
            continue
        w, h = word["bbox"][2:]
        total += count
        if h > 1.35*w:
            sideways += count
        elif w >= h and word["conf"] >= 65:
            good += count
    return good, sideways, total


def orient(image, words, boxes, read, warnings):
    """Try only the plausible axis. Keep original on weak or tied evidence."""
    good, sideways, total = _evidence(words)
    if not boxes or not total or good >= .65*total:
        return image, words
    vertical = sideways > .5*total or sum(b["height"] > b["width"] for b in boxes) > len(boxes)/2
    best, runner = good, 0
    chosen = image, words
    for turns in ((1, 3) if vertical else (2,)):
        rotated = np.ascontiguousarray(np.rot90(image, turns))
        tokens = read(rotated, lang="eng")
        score, _, size = _evidence(tokens)
        if score >= .65*size and score > best:
            runner, best = best, score
            chosen = rotated, tokens
        else:
            runner = max(runner, score)
    if best >= max(6, runner + 4, good + 4):
        return chosen
    warnings.append("Uncertain document orientation or text quality. Review labels and directions.")
    return image, words
