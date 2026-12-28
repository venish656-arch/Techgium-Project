"""Nested deletion and input interventions. Assignment targets never inferred from scores."""
import random,time
from statistics import mean
from shared.models import Architecture, Source
from t3.parser import parse_sources
from .candidates import summary,predict,pair,ratio
from .protocol import table,save,raw,hashlib
from .dataset import decode

LEVELS=[0,10,25,50,75,100]
EMPTY={'protocol':'UNKNOWN','fields':[],'data_type':None}

def slots(pool):
    return [(j,k,f) for j,(_,a,*_) in enumerate(pool) for k,i in enumerate(a.interfaces)
            for f,v in EMPTY.items() if getattr(i,f)!=v]

def change(pool,remove=(),condition='',ratio=0):
    data=[a.model_copy(deep=True) for _,a,*_ in pool]
    for j,k,f in remove:setattr(data[j].interfaces[k],f,EMPTY[f])
    rng=random.Random(7350)
    for a,(row,_,s,fs,ref) in zip(data,pool):
        for i in a.interfaces:
            if condition in EMPTY:setattr(i,condition,EMPTY[condition])
            target=next((f for f in fs if f.id in ref[i.id]['ids']),None)
            if not target:continue
            if condition=='conflict protocol' and target.protocol!='UNKNOWN':
                i.protocol='UART' if target.protocol!='UART' else 'CAN'
            if condition=='conflict type':i.data_type='double'
            if condition=='conflict fields':i.fields=['other_reading']
            if condition=='strong name conflict':
                i.name=target.name;i.data_type='double';i.fields=['other_reading']
            if condition=='weak name agreement':
                i.name='aux '+i.id;i.protocol=target.protocol;i.fields=target.fields;i.data_type=target.data_type
            if condition=='plural':i.name+='s'
            if condition=='abbreviation':i.name=''.join(w[:2] for w in i.name.split())
        plus=[]
        for j in range(round(len(fs)*ratio)):
            name=rng.choice(fs).name
            plus.append(Source(filename=f'aux{j}.c',text=f'void {name}_archive_{j}(int stamp) {{}}'))
        if condition=='declaration':plus=[Source(filename='other.h',text='void other(int sample);')]
        if condition=='empty sources':s=[]
        if plus or not s:
            copy={k:dict(v,ids=list(v['ids'])) for k,v in ref.items()}
            files=s+plus;new=parse_sources(files)
            index={(f.filename,f.line,f.name):f.id for f in new}
            for item in copy.values():
                item['ids']=[index.get(tuple(t),'PARSE_MISS') for t in item['targets']]
            # Stable original function identities across distractor insertion.
            old={(f.filename,f.line,f.name):f.id for f in fs}
            remap={f.id:old.get((f.filename,f.line,f.name),'X'+f.id) for f in new}
            for item in copy.values():item['ids']=[remap.get(k,k) for k in item['ids']]
            for f in new:f.id=remap[f.id]
            s,fs,ref=files,new,copy
        yield row,Architecture.model_validate(a),s,fs,ref

def run(pool,out,times,methods):
    base={};records=[];examples={};costs=[];patterns=[];areas={}
    def trial(data,condition,pattern=-1,level=0,removed=0):
        data=list(data)
        count=sum(len(s[3]) for s in data)
        masses=[];collisions=0
        for _,a,s,fs,refs in data:
            for i in a.interfaces:
                target=next((f for f in fs if f.id in refs[i.id]['ids']),None)
                if target:
                    masses.append(pair(i,target)[2])
                    collisions+=sum(pair(i,f)==pair(i,target) for f in fs)>1
        for m in methods:
            start=time.perf_counter_ns()
            rows=[r for sample in data for r in predict(sample,m)]
            costs.append(dict(condition=condition,pattern=pattern,level=level,method=m,ns=time.perf_counter_ns()-start))
            if condition=='nested' and not pattern and level==0:base[m]=rows
            aligned=[(a,b) for a,b in zip(base[m],rows) if a['correct']!=None]
            good=[(a,b) for a,b in aligned if a['correct'] and a['reference']]
            records.append(dict(method=m,condition=condition,pattern=pattern,level=level,removed=removed,
                candidates=count,mass=mean(masses) if masses else None,collisions=collisions,
                retained=sum(b['correct'] for a,b in good),original_links=len(good),
                introduced=sum(a['correct'] and not b['correct'] and bool(b['predicted']) for a,b in aligned),
                stable=sum(a['predicted']==b['predicted'] for a,b in aligned),
                to_review=sum(a['status']!='review' and b['status']=='review' for a,b in aligned),
                to_null=sum(a['status']!='unmatched' and b['status']=='unmatched' for a,b in aligned),
                **summary(rows)))
            if pattern<=0:
                example=next(predict(data[0],m,True))
                examples.setdefault(condition+str(level),{})[m]=example
    for j in range(5):
        seq=slots(pool);random.Random(7311+j).shuffle(seq)
        patterns.append(seq)
        for level in LEVELS:
            cut=round(len(seq)*level/100)
            trial(change(pool,seq[:cut]),'nested',j,level,cut/len(seq))
    for cond in [*EMPTY,'conflict protocol','conflict type','conflict fields','strong name conflict',
                 'weak name agreement','plural','abbreviation','declaration','empty sources']:
        trial(change(pool,condition=cond),cond)
    for pct in [0,25,50,100,200]:
        trial(change(pool,ratio=pct/100),'extras',level=pct)
    for m in methods:
        v=[x for x in records if x['method']==m and x['condition']=='nested']
        areas[m]=mean(sum((b['removed']-a['removed'])*(a['accuracy']+b['accuracy'])/2
            for a,b in zip(v[i:i+5],v[i+1:i+6])) for i in range(0,30,6))
    save(out/'patterns.json',patterns)
    save(out/'examples.json',examples)
    table(out/'robustness.csv',records)
    table(times/'stress_cost.csv',costs)
    return dict(rows=records,areas=areas)
