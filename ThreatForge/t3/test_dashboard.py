import csv
import json
import os
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import pytest
from t3.research.explainability.build import html, write_csv, ORIGINAL
from t3.research.explainability.dashboard_data import assemble
from t3.research.heldout.evaluate import evaluate
from t3.research.explainability.diagram import svg


def payload(s):
    return json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',s,re.S)[1])


def test_standalone_and_escaping():
    value={"test":"</script><script>alert('x')</script>"}
    s=html(value)
    assert payload(s)==value and value["test"] not in s
    assert not re.search(r"<script[^>]+src=|<link|@import|fetch\(|eval\(",s)
    for name in ["Overview","Traceability","Mapping Inspector","Review Queue","Research Lab"]:
        assert name in s


def test_csv_safe(tmp_path):
    p=tmp_path/"example.csv"
    write_csv(p,[dict(text=" =test",score=-.15)])
    with p.open(encoding="utf-8-sig") as f:
        assert next(csv.DictReader(f))=={"text":"' =test","score":"-0.15"}


@pytest.fixture(scope="module")
def bundle():
    root=Path(os.environ.get("M4C_RUN",ORIGINAL))
    if not root.is_dir():
        pytest.skip("External M4C measurements unavailable")
    return assemble(root,evaluate())


def test_measured_cards(bundle):
    rows=bundle["comparison"]
    assert len(rows)==14
    for r in rows:
        assert float(r["accuracy"])==int(r["correct"])/int(r["N"])
    assert [r["correct"] for r in rows[1::2]]==[r["correct"] for r in evaluate()["heldout_metrics"]]


def test_architectures_and_presets(bundle):
    assert len(bundle["examples"])==37
    for a in bundle["examples"]:
        assert len(ET.fromstring(svg(a["graph"])).findall("{*}g"))==len(a["graph"]["nodes"])
        for key,p in a["presets"].items():
            assert sum(p["weights"])==pytest.approx(1)
            assert 0<=p["eligibility"]<=p["auto"]<=1
            chosen=[r["function"] for r in p["rows"] if r["function"]]
            assert len(set(chosen))==len(chosen)
            assert not any("reference" in r for r in p["rows"])
        for i in a["rows"]:
            r=next(x for x in a["presets"]["Production"]["rows"] if x["interface"]==i["id"])
            assert r["function"]==i["mapping"]["function_id"]
            assert r["score"]==i["mapping"]["score"]
