"""No holdout reads permitted during selection."""
import sys
from statistics import mean,median,pstdev
from collections import Counter
from .dataset import load,freeze
from .protocol import GRID, METHODS, Path, save, read, table, sha, raw, hashlib
from .candidates import predict,summary

BENCH='018423a5f28922c9a8adbc68d49c26604df66f1e2ae44238f27188656697f72c'

def guard(d):
    if sha(d/'benchmark_manifest.json')!=BENCH:raise ValueError('benchmark version mismatch')

def grouped(rows,field):
    return {k:[r for r in rows if r[field]==k] for k in sorted({r[field] for r in rows})}

def rank(rows):
    out=[]
    for key in GRID:
        cohort=[r for r in rows if r['method']==key]
        m=summary(cohort)
        scores=[summary(g)['accuracy'] for g in grouped(cohort,'family').values()]
        out.append(dict(method=key,grouped=mean(scores),sd=pstdev(scores),
                        precision=m['auto_precision'],wrong=m['wrong_auto']))
    return sorted(out,key=lambda x:(-round(x['grouped'],12),-round(x['precision'] or 0,12),
            x['wrong'],round(x['sd'],12),GRID[x['method']] not in (0,1),list(GRID).index(x['method'])))

def folds(rows,field):
    out=[]
    for name,excluded in grouped(rows,field).items():
        train=[r for r in rows if r[field]!=name]
        key=rank(train)[0]['method']
        result={k:summary([r for r in excluded if r['method']==k]) for k in METHODS}
        out.append(dict(group=name,method=key,power=GRID[key],training=len({r['key'] for r in train}),
                        **result[key],fixed=result,delta=result[key]['accuracy']-result['A3']['accuracy']))
    scores=[x['accuracy'] for x in out]
    return dict(rows=out,mean=mean(scores),median=median(scores),sd=pstdev(scores),worst=min(scores),
                delta=mean(x['delta'] for x in out),choices=dict(Counter(x['method'] for x in out)))

def development(d):
    return [r for s in load(d,'development') for m in METHODS for r in predict(s,m)]

def choose(d):
    guard(d)
    rows=development(d)
    order=rank(rows)
    key=order[0]['method']
    for field in ['family','domain']:
        save(d/(field+'_folds.json'),folds(rows,field))
    lock=dict(selected=key,power=GRID[key],ranking=order,benchmark=BENCH,
              predictions=hashlib.sha256(raw(rows).encode()).hexdigest(),
              eligibility=.5,automatic=.75,weights=[.4,.3,.2,.1])
    save(d/'candidate_freeze.json',lock)
    print(lock,sha(d/'candidate_freeze.json'))

if __name__=='__main__':
    d=Path(sys.argv[2])/'data'
    {'freeze':freeze,'select':choose}[sys.argv[1]](d)
