from collections import Counter
from statistics import median
from t3.research.m9a.protocol import ROOT, read, save, table, sha
from t4.integration_research.study import inputs,pipeline,semantic
from t4.integration_research.scenarios import scenarios
from .performance import optimized,equal

def coverage(out):
    root=ROOT.parent/'M8'
    old=root/'run-20261228T090321652355Z'/'data'
    runs=read(old/'public_pipeline_results.json')
    counts=Counter(x['state'] for x in read(old/'transformations.json'))
    gaps=[];results=reviews=links=tested=0
    for key,d in scenarios().items():
        a,s=inputs(d)
        p,r=pipeline(a,s)
        assert equal((p,r),optimized(a,s))
        assert p.model_dump(mode='json')==runs[key]['plan'] and semantic(r)==runs[key]['results']
        for t in p.threats:
            reviews+=1
            i=next(i for i in a.interfaces if i.id==t.interface_id)
            m=next(m for m in p.mappings if m.interface_id==i.id)
            cases=[c for c in p.cases if c.threat_id==t.id]
            tested+=bool(cases)
            for c in cases or [None]:
                if c:
                    assert c.id in semantic(r)
                    results+=1
                    if m.function_id:
                        links+=1
                        continue
                reason=('No matching declaration supplied' if c else 'Review policy has no case kind in v1')
                gaps.append(dict(scenario=key,interface=i.id,protocol=i.protocol,review=t.id,
                    category=t.stride,title=t.title,case=c.id if c else None,mapping=m.status,
                    evidence=i.model_dump(),functions=[f.name for f in p.functions],
                    supplied=[f.filename for f in s],reason=reason,
                    explanation=('Intentional source omission. No reference supports recovery. No evidence of parser loss or a tie.'
                    if c else 'Intentional review only. No audit or privilege case defined.')))
    table(out/'coverage_gap_register.csv',gaps)
    timing=[]
    for name in ['090321652355','092825719934','092844256620']:
        samples=read(root/('run-20261228T'+name+'Z')/'data/timing.json')['samples']
        timing.append(median(x['ns']/1e6 for x in samples if x['stage']=='Pipeline' and x['interfaces']==50))
    report=dict(results=results,reviews=reviews,links=links,tested=tested,scenarios=len(runs),
        relations=dict(counts),historical=timing,gaps=gaps)
    save(out/'coverage_summary.json',report)
    return report
