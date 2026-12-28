"""Synthetic study invariants independent of evidence directory location."""
from copy import deepcopy
from random import Random
import pytest
from t3 import matcher
from t3.research.experiments.scoring import score as old
from t3.research.m9a.dataset import generate,decode,freeze,load,original,later
from t3.research.m9a.protocol import SPEC,save,sha,raw,GRID,METHODS
from t3.research.m9a.candidates import pair,score,terms,predict,solve,summary
from t3.research.m9a.selection import guard,development,folds,rank
from t3.research.m9a.statistics import paired,frontier
from t3.research.m9a.decision import recommend
from t3.research.m9a.dashboard import safe
from t3.research.m9a.stress import slots,change
from t3.research.m9a.run import PIN
from t3.research.m9a.selection import choose

@pytest.fixture(scope='module')
def d(tmp_path_factory):
    p=tmp_path_factory.mktemp('frozen')
    save(p/'protocol.json',SPEC)
    freeze(p)
    return p

def test_freeze(d):
    guard(d)
    assert not __import__('json').loads((d/'duplicate_audit.json').read_bytes())['near']

def test_cohorts(d):
    dev=list(load(d,'development'));test=list(load(d,'holdout'))
    assert (len(dev),len(test))==(36,24)
    assert not {x[0]['family'] for x in dev}&{x[0]['family'] for x in test}
    assert len({x[0]['domain'] for x in test})==6

def test_nominal_parse(d):
    for row,a,s,fs,refs in load(d,'holdout'):
        assert not row['missing'] and set(refs)=={i.id for i in a.interfaces}
        assert len(fs)==len(s) and all('PARSE_MISS' not in r['ids'] for r in refs.values())

def test_distinct_refs(d):
    kinds={'unique':1,'null':0,'multiple':2,'insufficient':0}
    rows=[v for *_,refs in load(d,'development') for v in refs.values()]
    assert {x['kind'] for x in rows}==set(kinds)
    assert all(len(x['ids'])==kinds[x['kind']] for x in rows)

def test_leakage():
    x,y=generate(1,8)
    assert (x,y)==generate(1,8)
    assert 'targets' not in raw(x) and all(i.startswith('I') for i in y)
    assert all('I'+str(i) not in raw(x['sources']) for i in range(100,110))

def test_tamper(d,tmp_path):
    import shutil
    q=shutil.copytree(d,tmp_path/'copy')
    (q/'development_references.json').write_text('{}')
    with pytest.raises(ValueError):list(load(q,'development'))
    (q/'benchmark_manifest.json').write_text('{}')
    with pytest.raises(ValueError):guard(q)

def test_select_without_holdout(d,tmp_path):
    import shutil
    q=shutil.copytree(d,tmp_path/'copy',ignore=shutil.ignore_patterns('holdout*'))
    choose(q)
    assert sha(q/'candidate_freeze.json')==PIN

def test_no_overwrite(d):
    with pytest.raises(FileExistsError):save(d/'protocol.json',{})

@pytest.fixture(scope='module')
def rows(d):return development(d)

@pytest.mark.parametrize('axis',['family','domain'])
def test_fold_exclusion(rows,axis):
    cv=folds(rows,axis)
    assert len(cv['rows'])==6
    for fold in cv['rows']:
        assert fold['training']+fold['architectures']==36
        assert rank([x for x in rows if x[axis]!=fold['group']])[0]['method']==fold['method']
        assert fold['accuracy']==fold['fixed'][fold['method']]['accuracy']

def test_balance(rows):
    assert all(sum(r['method']==m for r in rows)==216 for m in METHODS)

@pytest.mark.parametrize('pool',[lambda:original()[0],later])
def test_historical_parity(pool):
    for _,_,a,s,fs,refs in pool():
        assert solve('A3',a.interfaces,fs)[1]==matcher.match_interfaces(a.interfaces,fs)
        for i in a.interfaces:
            for f in fs:
                assert score('A5',pair(i,f))==old(i,f,strategy='M1')[0]

@pytest.mark.parametrize('method',list(METHODS))
def test_assignment_integrity(method,d):
    pool=list(load(d,'holdout'))
    for _,a,_,fs,_ in pool:
        mat,p=solve(method,a.interfaces,fs)
        used=[r.function_id for r in p if r.function_id]
        assert len(used)==len(set(used)) and len(p)==len(a.interfaces)
        for r in p:
            if r.function_id:
                assert .5<=r.score<=1 and round(r.score,4)==r.score==mat[r.interface_id][r.function_id]
                assert r.status=='review' or r.score>=.75
            else:assert r.score is None and r.status=='unmatched'
        if method in ('A0','A2'):
            assert p==matcher.match_interfaces(a.interfaces,fs,'exact' if method=='A0' else 'greedy')

def test_exact_gate():
    assert matcher.assign({'I':{'F':.4999}})[0].score==None
    assert matcher.assign({'I':{'F':.5}})[0].status=='review'
    assert matcher.assign({'I':{'F':.75}})[0].status=='matched'

def test_known_conflict():
    a,s,fs=decode(generate(1,0)[0])
    i=a.interfaces[0];f=fs[0]
    i.protocol='CAN';f.protocol='UART'
    v=pair(i,f)
    assert v[1][1] and not v[0][1]
    i.protocol='UNKNOWN'
    assert pair(i,f)[2]==pytest.approx(v[2]-.3)

def test_penalty():
    rec=([1,0,0,0],[True,False,False,False],.4)
    vals=[score(k,rec) for k in GRID]
    assert vals==sorted(vals,reverse=True) and vals[0]==1 and vals[-1]==.4
    assert score('A4',rec)==.25

def test_empty_mass():
    assert all(score(k,([0]*4,[False]*4,0))==0 for k in GRID)

def test_full_mass():
    assert {score(k,([.6,1,0,.5],[True]*4,1)) for k in GRID}=={.59}

def test_missing_terms():
    assert terms('A5',([0,1,0,0],[False,True,False,False],.3))==[0,1,0,0]

def test_nested(d):
    pool=list(load(d,'development'))
    seq=slots(pool);Random(7311).shuffle(seq)
    for amount in [1,20,100,len(seq)]:
        alt=list(change(pool,seq[:amount]))
        assert set(slots(alt))==set(seq[amount:])
        assert set(slots(pool))==set(seq)

def test_distractors(d):
    sample=next(load(d,'holdout'))
    altered=next(change([sample],ratio=2))
    assert len(altered[3])==3*len(sample[3]) and altered[4]==sample[4]

def test_declarations(d):
    sample=next(load(d,'holdout'))
    assert next(change([sample],condition='declaration'))[3]==sample[3]

def test_empty_sources(d):
    ex=next(change([next(load(d,'development'))],condition='empty sources'))
    assert all(r['status']=='unmatched' and not r['correct'] for r in predict(ex,'A3'))

def row(expected,got,status='matched',family='a'):
    return dict(key=family,reference=expected,predicted=got,status=status,kind='unique',
        correct=got==expected,family=family,acceptable=[])

def test_wrong_pair():
    v=summary([row('F','G')])
    assert v['FP']==v['FN']==v['wrong_auto']==1 and v['f1']==0

def test_null():
    v=summary([row(None,None,'unmatched')])
    assert v['TN']==1 and v['accuracy']==1 and v['precision'] is None

def test_mixed():
    v=summary([row(None,'F'),row('G','G','review'),row('K',None,'unmatched')])
    assert v['precision']==v['recall']==v['f1']==.5
    assert v['coverage']==v['review_rate']==v['accuracy']==1/3 and v['arch_accuracy']==0

def test_undefined():
    assert summary([])['accuracy'] is None
    assert summary([dict(row('X','X'),correct=None,kind='multiple')])['N']==0

def test_paired_identity():
    a=[row('X','X')]
    assert paired(a,a,20)['accuracy']['low']==paired(a,a,20)['accuracy']['high']==0

def test_paired_group():
    a=[row('X','Y')]*5+[row('Y','Y',family='b')]
    b=[row('X','X')]*5+[a[-1]]
    m=paired(a,b,100)
    assert m==paired(a,b,100)
    assert m['accuracy']['groups']==2 and m['accuracy']['p']==1
    assert m['accuracy']['low']==0 and m['accuracy']['high']==100

def test_paired_missing():
    a=[row(None,None,'unmatched')]
    assert paired(a,a,8)['auto_precision']['valid']==0

def test_frontier():
    rows=frontier([dict(accuracy=a,median=t) for a,t in [(1,2),(1,2),(.9,1),(.8,2),(1,3)]])
    assert [x['front'] for x in rows]==[True,True,True,False,False]

@pytest.mark.parametrize('acc,expected',[(None,'INSUFFICIENT_EVIDENCE'),(.5,'REGRESSION_DETECTED'),
 (.8,'KEEP_CURRENT_PRODUCTION'),(.91,'RECOMMEND_SEPARATE_PRODUCTION_REVIEW')])
def test_recommend(acc,expected):
    x=dict(accuracy=.8,auto_precision=1,coverage=.9,families={'a':{'accuracy':.8}})
    assert recommend(x,dict(x,accuracy=acc),1,0)[0]==expected

def test_escaping():
    import json
    value='</script><svg onload=bad>&'
    assert '<' not in safe(value) and json.loads(safe(value))==value
