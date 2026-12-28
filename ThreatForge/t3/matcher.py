"""Deterministic assignment for the team's synthetic interface metadata."""

import re
from typing import Literal, NamedTuple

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
    return _name_ratio(normalize_name(a), normalize_name(b))


def _name_ratio(left: str, right: str) -> float:
    return fuzz.ratio(left, right) / 100 if left and right else 0.0


def known_equal(a: str | None, b: str | None) -> float:
    """Protocols and data types both require an exact, known value."""
    return float(bool(a and a.strip() and a.strip().upper() != "UNKNOWN" and a == b))


def field_similarity(a: list[str], b: list[str]) -> float:
    """Jaccard overlap of distinct, nonempty normalized field names."""
    return _overlap(_field_set(a), _field_set(b))


def _field_set(fields: list[str]) -> frozenset[str]:
    return frozenset(filter(None, map(normalize_name, fields)))


def _overlap(left: frozenset[str], right: frozenset[str]) -> float:
    return len(left & right) / len(left | right) if left and right else 0.0


class _Prepared(NamedTuple):
    name: str
    protocol: str
    data_type: str | None
    fields: frozenset[str]


def _prepare(item: Interface | Function) -> _Prepared:
    return _Prepared(normalize_name(item.name), item.protocol, item.data_type, _field_set(item.fields))


def _features(i: _Prepared, f: _Prepared) -> dict[str, float]:
    return dict(name=_name_ratio(i.name, f.name),
                protocol=known_equal(i.protocol, f.protocol),
                data_type=known_equal(i.data_type, f.data_type),
                fields=_overlap(i.fields, f.fields))


def features(i: Interface, f: Function) -> dict[str, float]:
    return _features(_prepare(i), _prepare(f))


def contributions(i: Interface, f: Function) -> dict[str, float]:
    """Weighted terms for explanation only. Round after summing."""
    return _weighted(features(i, f))


def _weighted(values: dict[str, float]) -> dict[str, float]:
    weights = dict(name=0.40, protocol=0.30, data_type=0.20, fields=0.10)
    return {key: value * weights[key] for key, value in values.items()}


def similarity_matrix(interfaces: list[Interface], functions: list[Function]) -> Matrix:
    """Key both axes by validated IDs so duplicate labels stay distinct."""
    return _matrix(interfaces, functions, exact=False)


def _matrix(interfaces: list[Interface], functions: list[Function], *, exact: bool) -> Matrix:
    ids(interfaces)
    ids(functions)
    if not interfaces or not functions:
        return {key: {} for key in sorted(i.id for i in interfaces)}

    # Keep the columns for this call and prepare one interface at a time.
    columns = [(f.id, _prepare(f)) for f in sorted(functions, key=lambda f: f.id)]
    scores: Matrix = {}
    for item in sorted(interfaces, key=lambda i: i.id):
        i = _prepare(item)
        row = {}
        for key, f in columns:
            if exact and (not i.name or i.name != f.name):
                row[key] = 0.0
            else:
                row[key] = round(sum(_weighted(_features(i, f)).values()), 4)
        scores[item.id] = row
    return scores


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
    scores = _matrix(interfaces, functions, exact=method == "exact")
    if method not in ("exact", "greedy", "hungarian"):
        raise ValueError(f"Unknown method: {method}")
    return assign(scores, greedy=method != "hungarian")
