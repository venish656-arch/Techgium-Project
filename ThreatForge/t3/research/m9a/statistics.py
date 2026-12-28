"""Cluster counts, including FP and FN for a wrong non-null suggestion."""
from itertools import product
from random import Random
from .selection import grouped
from .candidates import summary

def paired(a,b,reps=10000):
    groups=[grouped(r,'family') for r in (a,b)]
    keys=sorted(groups[0])
    assert keys==sorted(groups[1])
    rng=Random(7330)
    schedules=[rng.choices(range(len(keys)),k=len(keys)) for _ in range(reps)]
    out={}
    for metric,num,den in [('accuracy','correct','N'),('f1','double','pairs'),('auto_precision','correct_auto','automatic')]:
        def counts(rows):
            m=summary(rows)
            m.update(double=2*m['TP'],pairs=2*m['TP']+m['FP']+m['FN'])
            return m[num],m[den]
        x,y=[[counts(g[k]) for k in keys] for g in groups]
        def value(v,idx):
            d=sum(v[i][1] for i in idx)
            return sum(v[i][0] for i in idx)/d if d else None
        def delta(idx):
            p,q=value(x,idx),value(y,idx)
            return None if p is None or q is None else 100*(q-p)
        samples=sorted(v for idx in schedules if (v:=delta(idx))!=None)
        n=len(samples)
        out[metric]=dict(groups=len(keys),valid=n,delta=delta(range(len(keys))),
            low=samples[int(.025*n)] if n else None,high=samples[int(.975*n)-1] if n else None)
        if metric=='accuracy':
            diffs=[b[0]-a[0] for a,b in zip(x,y)]
            out[metric]['p']=sum(abs(sum(i*j for i,j in zip(signs,diffs)))>=abs(sum(diffs))
                for signs in product([-1,1],repeat=len(keys)))/2**len(keys)
    return out

def frontier(rows):
    for x in rows:
        x['front']=not any(y['median']<=x['median'] and y['accuracy']>=x['accuracy']
            and (y['median']<x['median'] or y['accuracy']>x['accuracy']) for y in rows)
    return rows
