from shared.samples import sample, sources, Architecture
from t3.adapter import analyze
from t3.research.dataset import load
from t3.research.explainability.explanations import inspect, explain


def test_fixture_terms():
    a=sample(Architecture)
    p=analyze(a,sources())
    pair=explain(a.interfaces[0],p.functions[0])
    assert pair["score"]==pair["mass"]==1
    assert [r["contribution"] for r in pair["parts"]]==[.4,.3,.2,.1]
    assert pair["parts"][0]["normalized"]==["can speed"]*2


def test_unknown_and_mismatch():
    a=sample(Architecture)
    f=analyze(a,sources()).functions[0]
    i=a.interfaces[0].model_copy(update={"data_type":None,"fields":[]})
    assert explain(i,f)["mass"]==.7
    i.protocol="UART"
    x=explain(i,f)
    assert x["score"]==.4 and x["mass"]==.7 and x["evidence"]["disagreement"]==["protocol"]
    i.protocol="UNKNOWN"
    assert explain(i,f)["mass"]==.4


def test_rank_and_production_parity():
    outside=False
    for _,key,a,files,fs,_ in load()[0]:
        p=analyze(a,files)
        rows=inspect(a,fs,p.mappings)
        assert rows==inspect(a,fs[::-1],p.mappings[::-1])
        for r in rows:
            cs=r["candidates"]
            assert cs==sorted(cs,key=lambda f:(-f["score"],f["id"]))
            for f in cs:
                assert round(sum(t["contribution"] for t in f["parts"]),4)==f["score"]
            if r["rank"]:
                chosen=cs[r["rank"]-1]
                assert chosen["selected"] and chosen["score"]==r["mapping"]["score"]
                outside |= r["rank"]>1
    assert outside


def test_actual_perfect_error():
    _,_,a,files,fs,refs=next(x for x in load()[0] if x[1]=="D5-Lighting")
    r=next(x for x in inspect(a,fs,analyze(a,files).mappings) if x["id"]=="U197")
    assert r["mapping"]["score"]==1 and r["gap"]==0
    assert r["candidates"][0]["name"]=="can_lighting_level"
    assert refs["U197"].endswith(":can_lighting_level_right")
