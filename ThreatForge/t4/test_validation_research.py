"""Verify finite-domain evidence independently of presentation."""
import json
from collections import Counter
import pytest
from t4.validation_research import experiments as ex
from t4.validation_research.evaluate import compact
from t4.validation_demo.build import html


@pytest.fixture(scope="module")
def study():
    p = ex.native_plan()
    records = ex.sweep(p)
    return p, records, ex.summarize(p,records)


def test_reference():
    assert ex.REFERENCE == {"REJECT":(("REJECT","PASS"),("ACCEPT","FAIL"),("ERROR","ERROR")),
                            "LOCKED":(("LOCKED","PASS"),("UNLOCKED","FAIL"),("ERROR","ERROR"))}


def test_complete_profiles(study):
    p,records,(s,rows,_) = study
    assert len(records)==729 and len(rows)==4374
    for code, details in records.items():
        assert set(details)=={c.id for c in p.cases}
        for digit,case in zip(code,p.cases,strict=True):
            assert details[case.id]["status"] == ["PASS","FAIL","ERROR"][int(digit)]
    assert s["contract_valid"] == s["exact"] == 729


def test_confusion(study):
    _,_,(s,rows,_) = study
    assert Counter(r["reference"] for r in rows)==dict(PASS=1458,FAIL=1458,ERROR=1458)
    assert s["confusion"] == [[1458,0,0],[0,1458,0],[0,0,1458]]
    assert s["unexpected_success"] == 0


def test_isolation(study):
    iso = study[2][0]["isolation"]
    assert iso["directed"] == iso["correct"] == 8748 and iso["unique"] == 4374
    assert iso["matrix"] == [[1458*int(i==j) for i in range(6)] for j in range(6)]
    assert iso["unstable"] == iso["unrelated"] == iso["missing"] == 0


def test_detect_contamination(study):
    p,records,_ = study
    bad = dict(records)
    bad["000000"] = records["111111"]
    s,_,_ = ex.summarize(p,bad)
    assert s["exact"]==728 and s["isolation"]["unrelated"]>0


def test_restoration(study):
    p,records,_ = study
    before = ex.stable(ex.detailed(p)[1])
    _,rows = ex.controlled(p,"120010")
    assert [r["status"] for r in rows.values()] == ["FAIL","ERROR","PASS","PASS","FAIL","PASS"]
    assert before == ex.stable(ex.detailed(p)[1]) == records["000000"]


def test_shuffle(study):
    assert ex.sweep(study[0],True) == study[1]


def test_structural(study):
    assert all(ex.structural(study[0]).values())


def test_profile_validation(study):
    for code in ("001","000003"):
        with pytest.raises(ValueError):
            ex.controlled(study[0],code)


def test_compact_roundtrip(study):
    p,records,_ = study
    data = compact(p,records)
    page = html(data)
    embedded = json.loads(page.split('type="application/json">')[1].split("</script>")[0])
    for code,indices in embedded["profiles"].items():
        assert [embedded["bank"][i] for i in indices] == list(records[code].values())


def test_safe_portable_page():
    value = "</script><b>untrusted</b>"
    page = html(dict(label=value))
    assert value not in page and "default-src 'none'" in page
    assert all(t not in page for t in ("fetch(","innerHTML","https://","<script src=","eval("))
