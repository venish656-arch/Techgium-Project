"""Verify standalone content and exported evidence without a browser dependency."""
import csv
import hashlib
import json
import re

import pytest

from t4.policy_demo.build import build, html
from t4.policies.observations import experiment


@pytest.fixture(scope="module")
def lab(tmp_path_factory):
    return build(tmp_path_factory.mktemp("lab"))


def test_embedded_profiles(lab):
    page = (lab/"ThreatForge_Defensive_Policy_Lab.html").read_text(encoding="utf8")
    data = json.loads(page.split('type="application/json">')[1].split("</script>")[0])
    assert data["states"] == json.loads((lab/"data/policy_observations.json").read_bytes())
    assert len(data["states"]) == 64 and len(data["definitions"]) == 6
    assert data["named"] == [s["id"] for s in json.loads((lab/"data/named_scenarios.json").read_bytes())]
    assert all(name in page for name in ("Policy Overview", "Decision Inspector",
                                         "Scenario Comparison", "Coverage and Evidence"))
    assert "default-src 'none'" in page
    assert not re.search(r'<(?:script|link|img|iframe)\b[^>]*\b(?:src|href)=', page, re.I)


def test_embedded_label_is_inert():
    study = experiment()
    label = "</script><div>example</div>"
    study["states"]["S111111"]["name"] = label
    page = html(study)
    assert label not in page
    assert json.loads(page.split('type="application/json">')[1].split("</script>")[0])["states"]["S111111"]["name"] == label


def test_csv_matches_json(lab):
    data = lab/"data"
    records = json.loads((data/"policy_observations.json").read_bytes())
    for name, size in (("truth_table", 12), ("coverage", 12), ("isolation", 384), ("observations", 384)):
        with (data/f"policy_{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == size
        assert all(None not in row and None not in row.values() for row in rows)
    by_id = {r["observation_id"]: r for s in records.values() for r in s["observations"]}
    assert set(by_id) == {r["observation_id"] for r in rows}
    for row in rows:
        for key, value in by_id[row["observation_id"]].items():
            assert row[key] == str(value)


def test_rebuild_hashes(lab):
    second = build(lab.parent)
    assert lab != second
    manifest = "manifests/policy_manifest.json"
    hashes = json.loads((lab/manifest).read_bytes())["sha256"]
    assert len(hashes) == 10 and "m5_m6_demonstration.json" not in hashes
    assert json.loads((second/manifest).read_bytes())["sha256"] == hashes
    for name, digest in hashes.items():
        assert hashlib.sha256((second/"data"/name).read_bytes()).hexdigest() == digest
