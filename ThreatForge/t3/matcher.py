"""Deterministic assignment for the team's synthetic interface metadata."""

import re
from typing import Literal

from munkres import Munkres
from rapidfuzz import fuzz

from shared.models import Function, Interface, Mapping, ids

Matrix = dict[str, dict[str, float]]
Method = Literal["hungarian", "greedy", "exact"]
SCALE = 10_000
MIN_SCORE = 0.50


def normalize_name(name: str | None) -> str:
    """Split word boundaries, including the last capital in CANSpeed."""
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name or "")
    return " ".join(re.findall(r"[^\W_]+", words.lower()))


def name_similarity(a: str | None, b: str | None) -> float:
    left, right = normalize_name(a), normalize_name(b)
    return fuzz.ratio(left, right) / 100 if left and right else 0.0


def known_equal(a: str | None, b: str | None) -> float:
    """Protocols and data types both require an exact, known value."""
    return float(bool(a and a.strip() and a.strip().upper() != "UNKNOWN" and a == b))


def field_similarity(a: list[str], b: list[str]) -> float:
    """Jaccard overlap of distinct, nonempty normalized field names."""
    left = set(map(normalize_name, a)) - {""}
    right = set(map(normalize_name, b)) - {""}
    return len(left & right) / len(left | right) if left and right else 0.0


def features(i: Interface, f: Function) -> dict[str, float]:
    return dict(name=name_similarity(i.name, f.name),
                protocol=known_equal(i.protocol, f.protocol),
                data_type=known_equal(i.data_type, f.data_type),
                fields=field_similarity(i.fields, f.fields))


def contributions(i: Interface, f: Function) -> dict[str, float]:
    """Weighted terms for explanation only. Round after summing."""
    values = features(i, f)
    weights = dict(name=0.40, protocol=0.30, data_type=0.20, fields=0.10)
    return {key: value * weights[key] for key, value in values.items()}


def similarity_matrix(interfaces: list[Interface], functions: list[Function]) -> Matrix:
    """Key both axes by validated IDs so duplicate labels stay distinct."""
    ids(interfaces)
    ids(functions)
    columns = sorted(functions, key=lambda f: f.id)
    return {
        i.id: {f.id: round(sum(contributions(i, f).values()), 4) for f in columns}
        for i in sorted(interfaces, key=lambda i: i.id)
    }


def cost_matrix(scores: Matrix) -> list[list[int]]:
    """Sorted real columns followed by one zero-benefit option per row."""
    def cost(score: float) -> int:
        units = round(score * SCALE)
        return SCALE - units if units >= SCALE * MIN_SCORE else 2 * SCALE

    return [[cost(scores[i][f]) for f in sorted(scores[i])] + [SCALE] * len(scores)
            for i in sorted(scores)]


def assign(scores: Matrix, *, greedy: bool = False) -> list[Mapping]:
    """Solve a rectangular ID-keyed matrix, or take the best unused item per row."""
    rows = sorted(scores)
    if not rows:
        return []
    columns = sorted(scores[rows[0]])
    if any(sorted(row) != columns for row in scores.values()):
        raise ValueError("Each row must contain the same function IDs")
    costs = cost_matrix(scores)
    if greedy:
        available = list(range(len(columns) + len(rows)))
        selected = {}
        for r, row in enumerate(costs):
            c = min(available, key=row.__getitem__)
            selected[r] = c
            available.remove(c)
    else:
        # Extra columns guarantee Munkres pads only with zero-cost rows.
        selected = dict(Munkres().compute(costs))

    result = []
    for r, interface_id in enumerate(rows):
        c = selected[r]
        if c >= len(columns):
            result.append(Mapping(interface_id=interface_id, function_id=None,
                                  score=None, status="unmatched"))
        else:
            function_id = columns[c]
            score = round(scores[interface_id][function_id], 4)
            result.append(Mapping(interface_id=interface_id, function_id=function_id,
                                  score=score, status="matched" if score >= 0.75 else "review"))
    return result


def match_interfaces(interfaces: list[Interface], functions: list[Function],
                     method: Method = "hungarian") -> list[Mapping]:
    """Exact baseline uses greedy selection restricted to equal normalized names."""
    scores = similarity_matrix(interfaces, functions)
    if method == "exact":
        for i in interfaces:
            name = normalize_name(i.name)
            for f in functions:
                if not name or name != normalize_name(f.name):
                    scores[i.id][f.id] = 0.0
    elif method not in ("greedy", "hungarian"):
        raise ValueError(f"Unknown method: {method}")
    return assign(scores, greedy=method != "hungarian")
