"""Locked evaluation. Never selects on a holdout."""
import random, time, sys, csv
from collections import Counter
from statistics import mean,median
from t3 import matcher
from t3.research.metrics import macro
from t3.research.experiments.scoring import evaluate,summarize,ABLATIONS
from t4.integration_research.m9a.performance import optimized,pipeline,equal,stats
from t4.integration_research.m9a.coverage import coverage
from .protocol import read,save,raw,table,Path,sha,hashlib,METHODS
from .selection import guard,grouped,folds
from .dataset import load,original,later
from .candidates import summary,predict,solve
from .statistics import paired,frontier
from . import stress

PIN='d5d8d0520c7248d6b949d4c5d33dfacae7fc5c12d52b072eb33425256cf7c081'

def history():
    result={}
    for tag,pool in [('M4B',original()[0]),('M4D',later())]:
        for _,_,a,s,fs,_ in pool:
            assert solve('A3',a.interfaces,fs)[1]==matcher.match_interfaces(a.interfaces,fs)
            assert equal(pipeline(a,s),optimized(a,s))
        result[tag]={key:summarize(evaluate(pool,**kw)) for key,kw in
           dict(A3={},A4=dict(weights=(.25,)*4),A5=dict(strategy='M1'),
                A6=dict(strategy='M2'),A7=dict(weights=ABLATIONS[2])).items()}
    return result

def tags(r):
    reasons=[]
    if r['kind'] in ('multiple','insufficient','null'):reasons.append(r['kind'])
    if r['reference']=='PARSE_MISS':reasons.append('parser limitation')
    if r['displacement'] or (r['eligible'] and not r['predicted']):reasons.append('assignment conflict')
    if not r['eligible']:reasons.append('threshold rejection')
    if r['eligible']>1:reasons.append('competition')
    if r.get('loss')==0:reasons.append('objective tie')
    for c in r['competitors']:
        if c['id']!=r['reference']:continue
        if c['mass']<.75:reasons.append('low evidence')
        if c['values'][0]<.6:reasons.append('weak name')
        for j,k in enumerate(['name','protocol','type','fields']):
            if not c['mask'][j]:reasons.append('missing '+k)
            elif j and not c['values'][j]:reasons.append('conflicting '+k)
    return reasons or ['unresolved cause']

def run(d,label):
    lock=d/'data'
    guard(lock)
    if sha(lock/'candidate_freeze.json')!=PIN:raise ValueError('candidate mismatch')
    freeze=read(lock/'candidate_freeze.json')
    key=freeze['selected']
    out=d/label
    out.mkdir()
    times=d/('timing_'+label)
    times.mkdir()
    result=dict(selected=key,history=history(),coverage=coverage(out))
    details={};costs=[]
    for split in ('development','holdout'):
        pool=list(load(lock,split))
        for row,a,s,fs,ref in pool:
            assert equal(pipeline(a,s),optimized(a,s))
        rows=[r for sample in pool for m in METHODS for r in predict(sample,m)]
        if split=='development':
            assert hashlib.sha256(raw(rows).encode()).hexdigest()==freeze['predictions']
            for group in ('family','domain'):
                cv=folds(rows,group)
                assert cv==read(lock/(group+'_folds.json'))
                save(out/(group+'_folds.json'),cv)
            margins=[]
            for m in ['A3',key]:
                for gap in [0,.025,.05,.10,.15]:
                    alt=[dict(r,status='review') if r['status']=='matched' and r['margin']!=None
                         and r['margin']<=gap else r for r in rows if r['method']==m]
                    margins.append(dict(method=m,gap=gap,**summary(alt)))
            result['margins']=margins
        print(split,'evaluated',flush=True)
        table(out/(split+'_predictions.csv'),rows)
        groups=grouped(rows,'method')
        totals=[]
        for m,sub in groups.items():
            domains={k:dict(**summary(v),functions=sum(len(z[3]) for z in pool if z[0]['domain']==k))
                for k,v in grouped(sub,'domain').items()}
            totals.append(dict(method=m,**summary(sub),domains=domains,macro=macro(list(domains.values())),
                families={k:summary(v) for k,v in grouped(sub,'family').items()}))
        result[split]=totals
        table(out/(split+'_methods.csv'),totals)
        details[split]=[r for sample in pool for m in METHODS for r in predict(sample,m,True)]
        if split=='holdout':
            result['ci']=paired(groups['A3'],groups[key])
            base,alt=[[r for r in details[split] if r['method']==m] for m in ['A3',key]]
            errors=[];pairs=Counter()
            for x,y in zip(base,alt):
                state=('unscored' if x['correct']==None else
                    ['both wrong','improvement','regression','both correct'][2*x['correct']+y['correct']])
                pairs[state]+=1
                if state!='both correct':
                    errors.append(dict(key=x['key'],interface=x['interface'],domain=x['domain'],state=state,
                        reasons=tags(x if state=='improvement' else y),production=x,candidate=y))
            table(out/'error_analysis.csv',errors)
            result.update(errors=errors,pairs=dict(pairs))
    save(out/'details.json',details)
    rng=random.Random(7320)
    for j in range(10):
        for row,a,s,fs,refs in pool:
            for m in rng.sample(list(METHODS),len(METHODS)):
                t=time.perf_counter_ns()
                solve(m,a.interfaces,fs)
                costs.append(dict(method=m,trial=j,key=row['key'],ns=time.perf_counter_ns()-t))
    table(times/'matching.csv',costs)
    front=frontier([dict(method=m,accuracy=next(z['accuracy'] for z in totals if z['method']==m),
               **stats([r['ns']/1e6 for r in v])) for m,v in grouped(costs,'method').items()])
    save(times/'frontier.json',front)
    result['stress']=stress.run(pool,out,times,list(METHODS))
    save(out/'summary.json',result)
    print(result['pairs'],result['ci'],flush=True)

if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[2])
