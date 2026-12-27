"""Isolated, bounded stage measurements on separate inert workloads."""
import multiprocessing as mp
import random
import statistics as st
import time
from queue import Empty
from shared.models import Architecture, Interface, Source, Plan, check_plan
from t3.parser import parse_sources
from t3.matcher import similarity_matrix, cost_matrix, assign
from t3.stride import generate_reviews
from t3.adapter import analyze
from ..dataset import require

SIZES = [(10,15),(25,40),(50,75),(100,150),(200,300)]
STAGES = ("parse","matrix","cost","greedy","hungarian","policy","validation","pipeline")
BUDGET = 240


def workload(n,m,seed):
    rng = random.Random(seed+n)
    rows, lines = [], []
    for j in range(m):
        label = rng.choice(["cabin","fan","lamp","panel","room"])
        field = "speed" if j%3==0 else "level"
        name = f"can_{label}_{j}"
        lines.append(f"void {name}(int {field}) {{}}")
        if j<n:
            rows.append(Interface(id=f"I{j}",source_id="A",target_id="B",
                                  name=name.replace("_"," "), protocol="CAN",
                                  fields=[field] if j%5 else [], data_type=None if j%7==0 else "int",
                                  confidence=None))
    rng.shuffle(lines)
    a = Architecture(version="1.0",components=[dict(id="A",name="Sensor ECU"),
                     dict(id="B",name="Gateway ECU")], interfaces=rows,warnings=[])
    return a,[Source(filename="panel.c",text="\n".join(lines))]


def worker(n,m,seed,reps,q):
    a,files = workload(n,m,seed)
    expected = None
    for iteration in range(-2,reps):
        times = {}
        def timed(key,fn,*args):
            start = time.perf_counter_ns()
            value = fn(*args)
            times[key] = (time.perf_counter_ns()-start)/1e6
            return value
        fs = timed("parse",parse_sources,files)
        matrix = timed("matrix",similarity_matrix,a.interfaces,fs)
        costs = timed("cost",cost_matrix,matrix)
        require(len(fs)==m and len(costs)==n and len(costs[0])==n+m,"dimensions")
        methods = ["greedy","hungarian"]
        assignments = {}
        for method in (methods[::-1] if iteration%2 else methods):
            assignments[method] = timed(method,lambda: assign(matrix,greedy=method=="greedy"))
        maps = assignments["hungarian"]
        reviews,cases = timed("policy",generate_reviews,a,maps)
        plan = Plan(version="1.0", functions=fs,mappings=maps,threats=reviews,cases=cases,warnings=[])
        timed("validation",check_plan,a,files,plan)
        actual = timed("pipeline",analyze,a,files)
        require(actual.mappings==maps and actual.functions==fs and actual.threats==reviews
                and actual.cases==cases,"pipeline parity")
        check_plan(a,files,plan.model_copy(update={"mappings":assignments["greedy"]}))
        if expected is None:
            expected = actual
        require(actual==expected,"nonrepeatable workload")
        q.put((iteration,times))
    q.put(None)


def stats(xs):
    keys = "minimum median mean sd q1 q3 iqr maximum".split()
    if not xs:
        return dict.fromkeys(keys)
    q1,_,q3 = st.quantiles(xs,method="inclusive") if len(xs)>1 else [xs[0]]*3
    return dict(zip(keys,[min(xs),st.median(xs),st.mean(xs),st.stdev(xs) if len(xs)>1 else None,
                          q1,q3,q3-q1,max(xs)]))


def measure(n,m,seed,reps,budget=BUDGET):
    q = mp.Queue()
    proc = mp.Process(target=worker,args=(n,m,seed,reps,q))
    deadline = time.monotonic()+budget
    proc.start()
    raw, status = [], "timeout"
    try:
        while time.monotonic()<deadline:
            try:
                item = q.get(timeout=min(1,max(.001,deadline-time.monotonic())))
            except Empty:
                if proc.exitcode is not None:
                    raise RuntimeError("Timing worker exited prematurely")
                continue
            if item is None:
                status = "complete"
                break
            k, times = item
            raw.append(dict(interfaces=n,candidates=m,iteration=k,
                            phase="pilot" if k==-2 else "warmup" if k==-1 else "measured",**times))
    finally:
        if status=="timeout" and proc.is_alive():
            proc.terminate()
        proc.join()
        q.close()
    samples = [r for r in raw if r["iteration"]>=0]
    base = dict(interfaces=n,candidates=m,pairs=n*m,columns=m+n,padded_square=m+n,
                warmups=len(raw)-len(samples),requested=reps,repetitions=len(samples),
                budget_seconds=budget,status=status)
    summary = [dict(**base,stage=s,**stats([r[s] for r in samples])) for s in STAGES]
    return raw,summary,dict(**base,**{r["stage"]:r["median"] for r in summary})


def benchmark(seed, quick):
    raw, summary, scale = [],[],[]
    for n,m in SIZES[:2] if quick else SIZES:
        r,s,t = measure(n,m,seed,2 if quick else 10 if n<=50 else 5)
        raw.extend(r)
        summary.extend(s)
        scale.append(t)
        print(t,flush=True)
    return dict(runtime_raw=raw,runtime_summary=summary,scalability_summary=scale,
                pipeline_stage_timings=[r for r in summary if r["stage"]!="pipeline"])
