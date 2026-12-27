"""Verify the freeze and resolve every annotation before any predictions."""
import hashlib
import json
import re
from pathlib import Path

from shared.models import Architecture, Source
from t3.parser import parse_sources
from ..dataset import identity, load as original, require

HASHES = {
    "heldout_inputs": "c66c07462f8143923f6361dc998d4f074e83e7030be209302af2282af7d8e5a4",
    "heldout_references": "99760814ef4dc6d8eff58b97bf7bd8f10029356d8cd6753b37375fe511613a67",
    "protocol": "1030408e588b0235207f6f17005f15b6163cc00fe104f0d1519804432bd8d67b",
}


def read(name):
    raw = (Path(__file__).parent/"data"/(name+".json")).read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(raw).hexdigest() == HASHES[name], name)
    return json.loads(raw)


def load():
    read("protocol")
    refs = read("heldout_references")
    labels = {(r["architecture"], r["interface"]): r["reference"] for r in refs if r["reason"]}
    require(len(labels) == len(refs) == 60, "labels")
    seen = {(i.name, f.name) for _, _, a, _, fs, _ in original()[0] for i in a.interfaces for f in fs}
    pool = []
    for row in read("heldout_inputs"):
        key = row["key"]
        a = Architecture.model_validate(row["design"])
        files = [Source(**s) for s in row["sources"]]
        fs = parse_sources(files)
        pairs = {(i.name, f.name) for i in a.interfaces for f in fs}
        require(len(a.interfaces) == 5 and not seen.intersection(pairs), key)
        seen.update(pairs)
        lines = [line for s in files for line in s.text.splitlines()]
        require(all(re.fullmatch(r"void \w+\(\w+ \w+\) \{\}", line) for line in lines), key)
        require([f.name for f in fs] == [l[5:].split("(")[0] for l in lines], key)
        targets = {identity(f) for f in fs}
        truth = {i.id: labels.pop((key, i.id)) for i in a.interfaces}
        links = set(truth.values()) - {None}
        require(len(targets) == len(fs) and len(links) == 4 and links <= targets
                and None in truth.values(), key)
        pool.append((row["domain"], key, a, files, fs, truth))
    require(len(pool) == len({p[1] for p in pool}) == 12 and not labels, "scope")
    return pool
