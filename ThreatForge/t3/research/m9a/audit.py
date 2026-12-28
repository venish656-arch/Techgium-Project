"""Reconstruct paired decisions and timing summaries without relying on presentation code."""
from pathlib import Path
import sys, statistics as st
from collections import Counter
from .protocol import read,save,sha,table,ROOT
from .dataset import load
from .candidates import predict
from .stress import change
from t4.integration_research.m9a.performance import equal,pipeline,optimized

def audit(d):
    summary=read(d/'research_summary.json')
    details=read(d/'first/details.json')['holdout']
    base=[r for r in details if r['method']=='A3']
    report=[]
    for v in summary['holdout']:
        cohort=[x for x in details if x['method']==v['method']]
        counts=Counter()
        for x,y in zip(base,cohort):
            assert x['key']==y['key'] and x['interface']==y['interface']
            if y['kind'] in ('unique','null'):
                assert y['correct']==(y['predicted']==y['reference'])
                counts['N']+=1
                counts['correct']+=int(y['correct'])
                counts['TP']+=int(bool(y['reference']) and y['correct'])
                counts['FP']+=int(bool(y['predicted']) and not y['correct'])
                counts['FN']+=int(bool(y['reference']) and not y['correct'])
                counts['automatic']+=int(y['status']=='matched')
                counts['wrong_auto']+=int(y['status']=='matched' and not y['correct'])
            if y['eligible']>1:counts['competition']+=1
            if y.get('loss')==0:counts['ties']+=1
        assert all(counts[k]==v[k] for k in ['N','correct','TP','FP','FN','automatic','wrong_auto'])
        report.append(dict(method=v['method'],**counts))
    pool=list(load(d/'data','holdout'))
    transitions=[]
    for cond in ['protocol','data_type','fields','conflict protocol','conflict type','conflict fields',
                 'strong name conflict','weak name agreement']:
        for sample,derived in zip(pool,change(pool,condition=cond)):
            _,a,s,fs,refs=derived
            assert equal(pipeline(a,s),optimized(a,s))
            for method in ('A3','A5'):
                for x,y in zip(predict(sample,method,True),predict(derived,method,True)):
                    def evidence(z):
                        ordered=sorted(z['competitors'],key=lambda q:(-q['score'],q['id']))
                        return dict(order=[q['id'] for q in ordered],
                                    target=next((q for q in ordered if q['id']==z['reference']),None),
                                    choice=z['predicted'],status=z['status'],score=z['score'])
                    before,after=evidence(x),evidence(y)
                    transitions.append(dict(key=y['key'],interface=y['interface'],method=method,
                        condition=cond,kind=y['kind'],rank_change=before['order']!=after['order'],
                        before=before,after=after,correct=y['correct']))
    table(d/'condition_transitions.csv',transitions)
    perf=[]
    for j in range(5):
        session=read(d/f'perf/session{j}.json')
        for pos,n in enumerate(session['order']):
            for stage in ('O0','O1'):
                sub=[r for r in session['rows'] if r['size']==n and r['stage']==stage]
                assert sorted(x['trial'] for x in sub)==list(range(30))
                perf.append(dict(session=j,order=pos,stage=stage,interfaces=n,workload=sub[0]['workload'],
                    functions=n,case_count=5*n,reviews=6*n,bytes=sub[0]['bytes'],startup_ns=session['startup_ns'],
                    median_ms=st.median(x['ns'] for x in sub)/1e6,cpu_ms=st.median(x['cpu'] for x in sub)/1e6))
    table(d/'session_stability.csv',perf)
    for x in summary['result']['optimization']:
        v=[r for r in summary['samples'] if r['size']==x['size']]
        assert len({q['workload'] for q in v})==1
        for key,metric in [('O0','baseline'),('O1','optimized')]:
            vals=[r['ns']/1e6 for r in v if r['stage']==key]
            assert len(vals)==150 and st.median(vals)==x[metric]
    save(d/'manifests/independent_counts.json',report)
    print(report[3:6])
    print([(cond,sum(x['rank_change'] for x in transitions if x['method']=='A5' and x['condition']==cond)) for cond in ['protocol','conflict protocol','conflict type']])

if __name__=='__main__':audit(Path(sys.argv[1]))
