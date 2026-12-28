import pytest
from t4.integration_research.evaluate import study, scenarios, aggregate
from t4.integration_research.study import inputs, pipeline, relation, semantic


@pytest.fixture(scope="module")
def evidence():
    return study(scenarios())[0]


@pytest.mark.parametrize("index",range(1,16))
def test_relation(evidence,index):
    rows=[r for r in evidence["relations"] if r["relation"]==f"MR{index:02}"]
    executed=[r for r in rows if r["state"]!="NA"]
    assert len(executed)>1 and all(r["state"]=="PASS" for r in executed)
    for r in executed:
        a,b=r["before"],r["after"]
        if index==4:
            assert b==dict(list(a.items())[::2])
        elif index==5:
            assert b=={}
        elif index==6:
            assert {k:b[f"Alias{i}"] for i,k in enumerate(a)}==a
        elif index==7:
            assert len(b)==len(a)+1 and b["Additional"]==next(iter(a.values()))
        elif index in (13,14):
            assert r["changed"]==[next(iter(a))]
            assert next(iter(b.values()))["status"]==("ERROR" if index==13 else "FAIL")
        else:
            assert a==b


def test_nonapplicable(evidence):
    na=[x for x in evidence["relations"] if x["state"]=="NA"]
    assert na and all("required" in x["reason"] for x in na)
    assert evidence["summary"]["metrics"]["relations"][1]==len(evidence["relations"])-len(na)


def test_contaminated_reference():
    a,s=inputs(scenarios()["S00"])
    p,r=pipeline(a,s)
    r.results[0].evidence="Unexpected"
    assert relation(1,"S00",a,s,p,r)["state"]=="FAIL"


def test_failed_attempt_in_denominator():
    assert aggregate({},[],[],{"scenario":"ValueError"})["completion"]==[0,1,0]


def test_empty_scenario(evidence):
    item=evidence["runs"]["S16"]
    assert item["counts"]["coverage"] is None and item["results"]=={}


def test_review_only(evidence):
    assert sum(not x["id"] for x in evidence["traces"]["S00"])==2


def test_mapping_states(evidence):
    assert any(x["mapping"]=="review" for x in evidence["traces"]["S11"])
    assert all(x["source"] is None for x in evidence["traces"]["S13"])


def test_aggregate(evidence):
    s=evidence["summary"]
    assert not s["failures"] and s["structural"]==len(scenarios())
    assert s["metrics"]["reviews"][:2]==[99,130]
    assert s["metrics"]["trace"][:2]==[99,99]


def test_seeded_shuffle():
    a,s=inputs(scenarios()["S00"])
    p,r=pipeline(a,s)
    first=relation(3,"S00",a,s,p,r)
    assert list(first["after"])!=list(semantic(r))
    assert list(first["after"])==list(relation(3,"S00",a,s,p,r)["after"])
