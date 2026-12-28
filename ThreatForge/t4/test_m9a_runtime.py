import pytest
from t4.integration_research.m9a.performance import stats,optimized,equal,pipeline,workload,SIZES
from t4.integration_research.m9a.coverage import coverage
from t3 import matcher
from t3.research.m9a.protocol import raw
from t3.research.m9a.dataset import generate,decode

@pytest.mark.parametrize('n',SIZES)
def test_scope(n):
    a,s=workload(n)
    p,r=pipeline(a,s)
    assert len(p.functions)==n and len(p.threats)==6*n and len(r.results)==5*n
    assert equal((p,r),optimized(a,s))
    assert a==workload(n)[0] and s==workload(n)[1]

def test_duration_only():
    result=pipeline(*workload(1))
    p,r=result
    other=r.model_copy(deep=True)
    other.results[0].duration_ms+=2
    assert equal(result,(p,other))
    other.results[0].evidence='Different'
    assert not equal(result,(p,other))

def test_cache_lifetime():
    orig=matcher.normalize_name
    with pytest.raises(ValueError):optimized(None,[])
    assert matcher.normalize_name is orig

@pytest.mark.parametrize('family',[3,5,8,9])
def test_special_cases(family):
    a,s,fs=decode(generate(0,family)[0])
    assert equal(pipeline(a,s),optimized(a,s))

def test_ranks():
    v=stats(range(1,31))
    assert v['p90']==27 and v['p95']==29 and v['median']==15.5 and v['mad']==7.5

def test_zero_variability():
    v=stats([5]*30)
    assert v['sd']==v['cv']==v['iqr']==v['rmad']==0

def test_slow_tail():
    v=stats([1]*29+[100])
    assert v['maximum']==100 and v['mean']>v['median'] and v['p95']==1

def test_gap_register(tmp_path):
    r=coverage(tmp_path)
    assert (r['results'],r['links'],r['tested'],r['reviews'])==(99,92,99,130)
    assert len([x for x in r['gaps'] if not x['case']])==31
    assert {x['scenario'] for x in r['gaps'] if x['case']}=={'S07','S13'}
    assert r['relations']=={'PASS':237,'NA':18}
