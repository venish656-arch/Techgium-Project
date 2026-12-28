import math
from t3 import matcher as m
from t3.research.experiments.scoring import available, BASE
from t3.research.metrics import metrics,ratio
from .protocol import GRID

def pair(i,f):
    values=list(m.features(i,f).values())
    active=[a and b for a,b in zip(available(i),available(f))]
    mass=math.fsum(w for w,a in zip(BASE,active) if a)
    return values,active,mass

def terms(method,record):
    values,active,c=record
    weights={'A1':(1,0,0,0),'A4':(.25,)*4,'A7':(4/7,0,2/7,1/7)}.get(method,BASE)
    if method=='A6':method='A5'
    scale=(c**(GRID[method]-1) if c else 0) if method in GRID else 1
    return [x*w*scale for x,w in zip(values,weights)]

def score(method,record):
    return min(1.,max(0.,round(sum(terms(method,record)),4)))

def matrix(method,items,fs):
    if method in ('A0','A2','A3'):
        mat=m.similarity_matrix(items,fs)
        if method=='A0':
            for i in items:
                for f in fs:
                    if not m.normalize_name(i.name) or m.normalize_name(i.name)!=m.normalize_name(f.name):
                        mat[i.id][f.id]=0.
        return mat
    return {i.id:{f.id:score(method,pair(i,f)) for f in fs} for i in items}

def solve(method,items,fs):
    mat=matrix(method,items,fs)
    picks=m.assign(mat,greedy=method in ('A0','A2'))
    if method=='A6':
        for p in picks:
            if p.function_id:
                i=next(i for i in items if i.id==p.interface_id)
                f=next(f for f in fs if f.id==p.function_id)
                if sum(pair(i,f)[1])<2:p.status='review'
    return mat,picks

def predict(sample,method,detail=False):
    row,a,s,fs,refs=sample
    mat,picks=solve(method,a.interfaces,fs)
    objective=sum(p.score or 0 for p in picks)
    for p in picks:
        i=next(x for x in a.interfaces if x.id==p.interface_id)
        k=i.id;v=refs[k];target=next(iter(v['ids']),None)
        ranked=sorted(((score,f) for f,score in mat[k].items() if score>=.5),reverse=True)
        best=ranked[0][0] if ranked else None
        second=ranked[1][0] if len(ranked)>1 else None
        r=dict(key=row['key'],domain=row['domain'],family=row['family'],interface=k,method=method,
               kind=v['kind'],reference=target,acceptable=v['ids'],predicted=p.function_id,
               correct=p.function_id==target if v['kind'] in ('unique','null') else None,
               status=p.status,score=p.score,best=best,second=second,eligible=len(ranked),
               margin=round(best-second,4) if second!=None else None,
               displacement=round(best-p.score,4) if p.function_id else None)
        if detail:
            r.update(name=i.name,metadata=i.model_dump(),competitors=[])
            for f in fs:
                rec=pair(i,f)
                r['competitors'].append(dict(**f.model_dump(),values=rec[0],mask=rec[1],mass=rec[2],
                    contributions=terms(method,rec),score=mat[k][f.id]))
            if p.function_id and method not in ('A0','A2'):
                alt={**mat,k:{**mat[k],p.function_id:0}}
                r['loss']=round(objective-sum(x.score or 0 for x in m.assign(alt)),4)
        yield r

def summary(rows):
    scored=[r for r in rows if r['correct']!=None]
    v=metrics(scored)
    keys={x['key'] for x in scored}
    bad={x['key'] for x in scored if not x['correct']}
    return dict(**v,architectures=len(keys),exact=len(keys-bad),arch_accuracy=ratio(len(keys-bad),len(keys)),
        incorrect_auto=ratio(v['wrong_auto'],v['automatic']),interfaces=len(rows),
        multiple=sum(x['kind']=='multiple' for x in rows),insufficient=sum(x['kind']=='insufficient' for x in rows),
        acceptable_multiple=sum(x['kind']=='multiple' and x['predicted'] in x['acceptable'] for x in rows),
        sparse_auto=sum(x['kind']=='insufficient' and x['status']=='matched' for x in rows))
