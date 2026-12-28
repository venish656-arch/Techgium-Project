"""One process, one shuffled workload sequence. No optimization in the normal path."""
import cProfile, pstats, platform, time, random, os, sys, subprocess, hashlib, gc
from statistics import mean, median, stdev
from math import ceil
from functools import lru_cache
from unittest.mock import patch
from importlib.metadata import version
from t3 import matcher, adapter, stride
from t4 import adapter as t4
from shared.models import check_plan, check_results
from t4.integration_research.study import pipeline, semantic
from t4.integration_research.scenarios import workload
from t3.research.m9a.protocol import Path,read,raw,save,table

SIZES=[1,2,5,10,25,50]
clock=time.perf_counter_ns

def optimized(a,s):
    # Single-threaded research process only. Cache dies on returning from this call.
    with patch.object(matcher,'normalize_name',lru_cache(maxsize=4096)(matcher.normalize_name)):
        return pipeline(a,s)

def equal(x,y):
    return x[0]==y[0] and semantic(x[1])==semantic(y[1])

def stats(xs):
    v=sorted(xs)
    q=lambda p:v[ceil(p*len(v))-1]
    m=median(v)
    sd=stdev(v) if len(v)>1 else 0
    mad=median(abs(x-m) for x in v)
    return dict(n=len(v),minimum=min(v),mean=mean(v),median=m,p90=q(.90),p95=q(.95),
                maximum=max(v),sd=sd,cv=sd/mean(v) if mean(v) else None,mad=mad,
                iqr=q(.75)-q(.25),rmad=mad/m if m else None)

def worker(d,j,start):
    startup=clock()-start
    order=SIZES.copy()
    random.Random(7340+j).shuffle(order)
    rows=[]
    for pos,n in enumerate(order):
        a,s=workload(n)
        h=hashlib.sha256(raw([a.model_dump(),[f.model_dump() for f in s]]).encode()).hexdigest()
        def measure(stage,trial,fn):
            cpu=time.process_time_ns()
            t=clock()
            value=fn()
            elapsed=clock()-t
            rows.append(dict(session=j,order=pos,size=n,stage=stage,trial=trial,ns=elapsed,
                cpu=time.process_time_ns()-cpu,workload=h,bytes=sum(len(f.text.encode()) for f in s),
                collections=sum(g['collections'] for g in gc.get_stats())))
            return value
        base=measure('first',0,lambda:pipeline(a,s))
        p,r=base
        assert (len(p.functions),len(p.threats),len(p.cases))==(n,6*n,5*n)
        for k in range(-3,30):
            for b in [(k+j)%2,1-(k+j)%2]:
                fn=[pipeline,optimized][b]
                v=measure(('warm' if k<0 else '')+['O0','O1'][b],k,lambda:fn(a,s))
                if not equal(base,v):
                    raise ValueError('parity')
        matrix=matcher.similarity_matrix(a.interfaces,p.functions)
        stages=dict(T3=lambda:adapter.analyze(a,s),T4=lambda:t4.validate(p),
                    Plan=lambda:check_plan(a,s,p),Results=lambda:check_results(p,r),
                    parse=lambda:adapter.parse_sources(s),features=lambda:matcher.similarity_matrix(a.interfaces,p.functions),
                    assignment=lambda:matcher.assign(matrix),reviews=lambda:stride.generate_reviews(a,p.mappings))
        for key,f in stages.items():
            for k in range(5):
                measure(key,k,f)
    save(d/f'session{j}.json',dict(startup_ns=startup,rows=rows,order=order))

def run(d):
    d.mkdir()
    save(d/'environment.json',dict(os=platform.platform(),cpu=platform.processor(),logical=os.cpu_count(),
        python=platform.python_version(),timer=str(time.get_clock_info('perf_counter')),utc=time.time(),
        packages={k:version(k) for k in ['pydantic','rapidfuzz','munkres','tree-sitter','tree-sitter-c','tree-sitter-cpp']}))
    prof=cProfile.Profile()
    p,r=prof.runcall(pipeline,*workload(50))
    prof.runcall(r.model_dump_json)
    ps=pstats.Stats(prof).strip_dirs()
    profile=[dict(fn=f'{Path(f).name}:{l}:{k}',calls=v[1],self_ms=v[2]*1000,cumulative_ms=v[3]*1000,
                  self_percent=100*v[2]/ps.total_tt) for (f,l,k),v in ps.stats.items()]
    table(d/'profile.csv',sorted(profile,key=lambda r:-r['cumulative_ms']))
    for j in range(5):
        subprocess.run([sys.executable,'-m','t4.integration_research.m9a.performance',str(d),str(j),str(clock())],check=True)
        print('session',j,flush=True)
    summarize(d)

def summarize(d):
    rows=sum([read(d/f'session{j}.json')['rows'] for j in range(5)],[])
    table(d/'performance_samples.csv',rows)
    out=[]
    for n in SIZES:
        for stage in sorted({r['stage'] for r in rows}):
            sub=[x for x in rows if x['stage']==stage and x['size']==n]
            sessions=[median(x['ns']/1e6 for x in sub if x['session']==j) for j in range(5)]
            out.append(dict(stage=stage,size=n,sessions=sessions,between=stats(sessions),
                            cpu=median(x['cpu']/1e6 for x in sub),**stats([x['ns']/1e6 for x in sub])))
    table(d/'performance_summary.csv',out)
    save(d/'summary.json',out)

if __name__=='__main__':
    d=Path(sys.argv[1])/'perf' if len(sys.argv)==2 else Path(sys.argv[1])
    run(d) if len(sys.argv)==2 else worker(d,int(sys.argv[2]),int(sys.argv[3]))
