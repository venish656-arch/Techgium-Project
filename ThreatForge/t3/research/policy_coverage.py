"""Independent expectations transcribed from the educational v1 reference plan."""
from collections import Counter

from shared.models import Architecture, Mapping
from t3.stride import generate_reviews
from .dataset import read, require

# Semantic identity is (category, topic); values are expected case kinds.
EXPECTED = {
    "sensor": {
        ("S", "Sender identity"): "AUTHORIZATION",
        ("D", "Message length policy"): "LENGTH",
        ("S", "Duplicate message policy"): "FRESHNESS",
        ("T", "Gateway image integrity policy"): "INTEGRITY",
        ("T", "Value range"): "INPUT_RANGE",
        ("R", "Gateway audit trail"): None,
    },
    "debug": {("I", "Debug access"): "DEBUG_LOCK", ("E", "Debug permissions"): None},
    None: {},
}


def evaluate_policy():
    rows = []
    for item in read("policy_benchmark"):
        a = Architecture.model_validate(item["design"])
        status = item["status"]
        score = {"matched": 1., "review": .6, "unmatched": None}[status]
        mappings = [Mapping(interface_id=i.id, status=status, score=score,
                            function_id="F" + i.id if score else None) for i in a.interfaces]
        reviews, cases = generate_reviews(a, mappings)
        ids = {t.id for t in reviews}
        require(len(ids) == len(reviews) and len({c.id for c in cases}) == len(cases)
                and all(c.threat_id in ids for c in cases)
                and all(t.interface_id in item["expected"] for t in reviews)
                and set(item["expected"]) == {i.id for i in a.interfaces}, "Invalid policy IDs")
        for key, label in sorted(item["expected"].items()):
            expected = EXPECTED[label]
            actual = [t for t in reviews if t.interface_id == key]
            found = Counter()
            linked = preserved = generated_cases = 0
            for t in actual:
                topic = t.title.removesuffix(" requires review").removesuffix(" require review")
                rule = (t.stride, topic)
                found[rule] += 1
                children = [c for c in cases if c.threat_id == t.id]
                generated_cases += len(children)
                if rule not in expected or found[rule] > 1:
                    continue
                kind = expected[rule]
                if kind is None:
                    preserved += not children
                else:
                    outcome = "LOCKED" if kind == "DEBUG_LOCK" else "REJECT"
                    linked += [(c.kind, c.expected) for c in children] == [(kind, outcome)]
            wanted = Counter(expected.keys())
            missing = sum((wanted - found).values())
            rows.append(dict(example=item["example"], interface=key, status=status,
                             context=label or "unsupported", supported=int(bool(label)),
                             recognized=int(bool(label) and not missing),
                             restrained=int(not label and not actual),
                             expected=len(expected), generated=len(actual), missing=missing,
                             unexpected=sum((found - wanted).values()),
                             expected_cases=sum(bool(k) for k in expected.values()),
                             generated_cases=generated_cases, linked=linked,
                             review_only=list(expected.values()).count(None), preserved=preserved,
                             valid_risks=sum(t.risk == t.likelihood*t.impact for t in actual),
                             valid_ids=1))
    totals = {k: sum(r[k] for r in rows) for k, v in rows[0].items() if isinstance(v, int)}
    totals.update(examples=len({r["example"] for r in rows}), contexts=len(rows),
                  unsupported=len(rows)-totals["supported"])
    return rows, totals
