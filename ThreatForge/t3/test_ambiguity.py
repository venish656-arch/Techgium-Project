from shared.samples import sample, sources, Architecture
from t3.adapter import analyze
from t3.matcher import match_interfaces
from t3.research.explainability.explanations import inspect, band


def test_no_candidates():
    a=sample(Architecture)
    for r in inspect(a,[],match_interfaces(a.interfaces,[])):
        assert not r["candidates"] and not r["eligible"]
        assert r["gap"] is r["rank"] is r["margin"] is r["contested"] is None


def test_single_and_tie():
    a=sample(Architecture)
    f=analyze(a,sources()).functions[0]
    m=match_interfaces(a.interfaces,[f])
    assert inspect(a,[f],m)[0]["margin"] is None
    fs=[f,f.model_copy(update={"id":"Twin"})]
    ms=match_interfaces(a.interfaces,fs)
    before=[r.model_copy(deep=True) for r in ms]
    r=inspect(a,fs,ms)[0]
    assert r["margin"]==r["gap"]==0 and r["ties"]==r["eligible"]==2
    assert r["near"]==1 and ms==before


def test_band_boundaries_and_exclusion():
    assert list(map(band,[.0499,.05,.1499,.15]))==["Small","Moderate","Moderate","Larger"]
    a=sample(Architecture)
    p=analyze(a,sources())
    r=inspect(a,p.functions,p.mappings)[0]
    assert r["band"]=="Larger" and r["gap"]==1 and r["delta"]==0
