"""Small arithmetic and protocol checks. No OCR or network activity."""
import ast
import json
from copy import deepcopy
from pathlib import Path

import pytest

from t2.research import generator
from t2.research.generator import make, digest, encoded, validate
from t2.research.metrics import score, rates, symptoms, review, bin_id, match
from t2.research.report import bootstrap, confidence
from t2.research.worker import reusable, save


def example():
    g = dict(components=[dict(id='a',name='Sun'),dict(id='b',name='Moon'),dict(id='c',name='Star')],
             interfaces=[dict(source_id='a',target_id='b',name='CAN Orbit',
                              protocol='CAN',data_type='int16_t',fields=['x','y'])], rule='exact')
    p = deepcopy(g)
    p['warnings']=[]
    p['interfaces'][0]['confidence']=.9
    return g, dict(status='valid',prediction=p)


def test_spec_independent():
    tree=ast.parse(Path(generator.__file__).read_bytes())
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            assert not (getattr(node,'module','') or '').startswith('t2')
            assert all(not module.name.startswith('t2') for module in node.names)


def test_deterministic():
    g,ext,b=make(1,3)
    assert ext=='pdf' and (g,ext,b)==make(1,3)
    assert make(1,3,7301)[2]!=b
    assert digest(b)!=digest(b+b'!')


def test_family_rotation():
    group=[make(5,i)[0] for i in range(4)]
    assert len({x['family'] for x in group})==1
    assert len({encoded(x['interfaces']) for x in group})==1
    assert len({x['variant'] for x in group})==4
    assert group[0]['family']!=make(5,4)[0]['family']


def test_bad_endpoint():
    g,_=example()
    g['interfaces'][0]['source_id']='absent'
    with pytest.raises(AssertionError):
        validate(g)


def test_direction_and_bounds():
    for i in (0,1):
        g,_,_=make(1,i)
        validate(g)
        p,q=g['arrows'][0]
        assert (p[0]<q[0])==(i==0)
        assert g['interfaces'][0]['source_id']==f'N{i}'


def test_reordered_ids():
    g,r=example()
    p=r['prediction']
    p['components'][0]['id']='new'
    p['components'].reverse()
    p['interfaces'][0]['source_id']='new'
    c,obs=score(g,r)
    assert c['exact']==1 and obs==[(.9,1,0)] and rates(c)['field_f1']==1


def test_missing():
    g,_=example()
    c,_=score(g,dict(status='unexpected',prediction=None))
    assert c['component_fn']==3 and c['directed_fn']==1
    assert rates(c)['component_all_char_rate']==1
    assert rates(c)['component_matched_word_rate'] is None
    assert 'exception' in symptoms(c,g)


def test_duplicate():
    g,r=example()
    r['prediction']['components'].append(dict(id='d',name='Moon'))
    c,_=score(g,r)
    assert c['duplicates']==1 and c['component_tp']==3 and c['component_fp']==1
    assert not c['exact'] and c['ties']==1


def test_missing_component():
    g,r=example()
    r['prediction']['components'].pop()
    c,_=score(g,r)
    assert c['component_fn']==1 and c['usable'] and not c['topology']


def test_reverse():
    g,r=example()
    r['prediction']['interfaces'][0].update(source_id='b',target_id='a')
    c,_=score(g,r)
    assert c['reversed']==c['undirected_tp']==1 and c['directed_tp']==0
    assert c['high_wrong']==1 and c['silent_wrong']==1


def test_wrong_endpoint():
    g,r=example()
    r['prediction']['interfaces'][0]['target_id']='c'
    c,_=score(g,r)
    assert c['wrong_pair']==1 and not c['undirected_tp']


def test_duplicate_edge():
    g,r=example()
    r['prediction']['interfaces']*=2
    c,obs=score(g,r)
    assert c['directed_fp']==1 and sum(x[1] for x in obs)==1


def test_metadata():
    g,r=example()
    r['prediction']['interfaces'][0].update(protocol='UNKNOWN',fields=['x','z','u'],data_type='float')
    c,_=score(g,r)
    assert c['topology'] and not c['exact'] and c['protocol_unknown']==c['data_type_wrong']==1
    assert rates(c)['field_precision']==1/3 and rates(c)['field_recall']==.5
    assert rates(c)['field_f1']==.4


def test_unknown_and_invented():
    g,r=example()
    g['interfaces'][0].update(fields=[],data_type=None,protocol='UNKNOWN')
    r['prediction']['interfaces'][0]['data_type']=None
    c,_=score(g,r)
    assert c['data_type_absent_right']==c['fields_invented']==c['protocol_invented']==1


def test_char_word_distance():
    g,r=example()
    r['prediction']['interfaces'][0]['name']='CAN orbit'
    c,_=score(g,r)
    assert rates(c)['interface_all_char_rate']==1/9 and rates(c)['interface_all_word_rate']==.5


def test_missing_edge():
    g,r=example()
    r['prediction']['interfaces']=[]
    c,_=score(g,r)
    assert rates(c)['name_conditional'] is None and rates(c)['name']==0
    assert rates(c)['interface_all_char_rate']==1


def test_bins():
    assert [bin_id(i) for i in (None,0,.499,.5,.7,.85,.95,1)]==[None,0,0,.5,.7,.85,.95,.95]
    row=confidence({},[(None,1,0),(.9,0,0),(.95,1,0)])[3]
    assert row['missing']==1 and row['coverage']==2/3 and row['retained_accuracy']==.5


def test_ambiguous():
    g,r=example()
    p=r['prediction']
    p['warnings']=['Ambiguous connector']
    assert not review('plain',p)
    p['interfaces']=[]
    assert review('double',p)
    assert not review('unresolved',dict(p,warnings=[]))


def test_resume(tmp_path):
    p=tmp_path/'case.json'
    save(p,dict(identity='a',complete=True,ms=1,status='valid',prediction={}))
    assert reusable(p,'a') and not reusable(p,'b')
    save(p,dict(identity='a',complete=False))
    assert not reusable(p,'a')
    p.write_bytes(b'{')
    assert not reusable(p,'a')


def test_bootstrap():
    samples=[(i,1) for i in range(12)]+[(0,-1)]
    assert tuple(bootstrap(samples))==tuple(bootstrap(samples))
    assert bootstrap(samples[:5])==(None,None)
    assert tuple(bootstrap(samples[:12]))==(1,1)


def test_corrupted_dataset(tmp_path):
    from t2.research.reproduce import generate
    generate(tmp_path, smoke=True)
    case=tmp_path/'dataset/D1-01.json'
    case.write_bytes(b'{}')
    with pytest.raises(AssertionError):
        generate(tmp_path, smoke=True)


def test_no_credit_from_wrong_parallel_metadata():
    g,r=example()
    e=deepcopy(g['interfaces'][0])
    e['name']='Second'
    g['interfaces'].append(e)
    r['prediction']['interfaces'].insert(0,dict(e,confidence=None))
    c,_=score(g,r)
    assert c['topology'] and not c['exact'] and c['name_exact']==0


def test_absent_confidence_has_no_bin():
    row=confidence({},[(None,0,1)])[0]
    assert row['missing']==1 and row['mean_conf'] is None and row['heuristic_ece'] is None


def test_symmetric_matching_tie_is_stable():
    g,r=example()
    nodes=r['prediction']['components']
    nodes.append(dict(id='z',name='Sun'))
    assert match(g['components'],nodes)==match(g['components'],list(reversed(nodes)))


def test_malformed_rejection_is_separate():
    g,_=example()
    g.update(components=[],interfaces=[],rule='reject')
    c,_=score(g,dict(status='controlled',prediction=None))
    assert c['success'] and not c['exact'] and rates(c)['directed_f1'] is None
