"""Validate frozen inputs before any assignment. Fail closed on parsing losses."""
import hashlib
import json
from pathlib import Path

from shared.models import Architecture, Source
from t3.parser import parse_sources

HASHES = {
    "mapping_benchmark": "d2846e3e51708d26935fa20dc590c679a1cf8c8753d4365d1816fbc4086541d8",
    "mapping_ground_truth": "94e1bf7878b68edc8a0356ab14eddb32c879fe357dac6d3073b2902fb1ccdb51",
    "policy_benchmark": "48fe39777b5b44f573d2eb3605937d0942151979baa154f195749dc7132a48bd",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    raw = (Path(__file__).parent / "data" / (name + ".json")).read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == HASHES[name], f"Frozen file changed: {name}")
    return json.loads(raw)


def identity(f):
    return f"{f.filename}:{f.name}"


def load():
    return validate(read("mapping_benchmark"), read("mapping_ground_truth"))


def validate(examples, labels):
    truth = {}
    for row in labels:
        key = row["scenario"], row["architecture"], row["interface"]
        require(key not in truth and row["justification"] and row["provenance"], key)
        truth[key] = row["target"]

    seen, designs, pool = set(), set(), []
    for item in examples:
        d, name = item["scenario"], item["architecture"]
        a = Architecture.model_validate(item["design"])
        files = [Source.model_validate(s) for s in item["sources"]]
        signature = (a.model_dump_json(), tuple(s.text for s in files))
        require(name not in seen and signature not in designs and len(a.interfaces) == 5, name)
        seen.add(name)
        designs.add(signature)
        functions = parse_sources(files)
        # The authoring format has exactly one simple void definition per line.
        declared = [s.filename + ":" + line.split("(")[0].removeprefix("void ")
                    for s in files for line in s.text.splitlines()]
        actual = [identity(f) for f in functions]
        require(actual == declared and len(set(actual)) == len(actual), f"Parsing loss: {name}")
        refs = {}
        for i in a.interfaces:
            key = d, name, i.id
            require(key in truth, key)
            target = truth.pop(key)
            require(target is None or (target in actual and target not in refs.values()), key)
            refs[i.id] = target
        pool.append((d, name, a, files, functions, refs))
    require(not truth and len(pool) == 24, "Unexpected labels or architecture count")
    summary = []
    for j in range(1, 7):
        d = f"D{j}"
        group = [p for p in pool if p[0] == d]
        nulls = sum(list(p[5].values()).count(None) for p in group)
        require(len(group) == 4 and nulls == (10 if j == 6 else 0), d)
        summary.append(dict(scenario=d, architectures=len(group), interfaces=5*len(group),
                            candidates=sum(len(p[4]) for p in group), linked=20-nulls,
                            unmatched=nulls, parsing_exclusions=0))
    return pool, summary
