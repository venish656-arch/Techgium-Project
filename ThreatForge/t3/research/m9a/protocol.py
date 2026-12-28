import json, hashlib, datetime, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]/'ThreatForge-Research-Results'/'M9A'
METHODS = dict(A0='normalized exact greedy with production gate', A1='name only',
 A2='weighted greedy', A3='production .4 .3 .2 .1', A4='equal .25',
 A5='M1 / AEM 0', A6='M2 / M1 plus review below two active features',
 A7='no protocol 4:0:2:1', A825='AEM .25', A850='AEM .50', A875='AEM .75')
GRID = dict(A5=0.,A825=.25,A850=.5,A875=.75,A3=1.)
SPEC = dict(version='9A.1', seeds=dict(main=7309,dataset=7310,degrade=7311,order=7320,
 bootstrap=7330,performance=7340,stress=7350), methods=METHODS, grid=GRID,
 question='Can discounting sparse evidence improve exact decisions without losing automatic coverage? Does local normalization reuse reduce latency?',
 design='Six fictional domains x ten topology families. First six families development, last four locked. M4B/D historical parity only. Semantic labels before parsing. Exact decisions include nulls. Multiple or insufficient references descriptive only. Reject invalid models. Keep parse misses.',
 scoring='S=sum(w*a*s)*C^(lambda-1), C=sum(w*a). Zero if C=0. Both sides known required. Contradictions available. Sorted Munkres, zero dummy, round 4, gates .50/.75 except A0/A2 greedy and A6 review guard.',
 select='Equal family mean exact accuracy, pooled automatic precision, fewer wrong automatic, lower family SD, endpoints then grid order. Round ties to 12 decimals. Outer leave-family/domain-out selects on other development groups only. Domain folds share template designs, test vocabulary transfer only.',
 secondary='Pair P/R/F1, automatic precision/coverage, review, abstention, architecture exact, overhead. Margins dev only 0/.025/.05/.10/.15. Matched-stage Pareto maximize accuracy minimize median ms.',
 stress='Five nested optional interface masks 0/10/25/50/75/100%. Single omissions and known conflicts. Plurals, abbreviation, duplicates, empty, declarations, distractors 0/25/50/100/200%. Conditional on latent identity. Flag collisions.',
 inference='10k paired template cluster percentile 95% bootstrap, exact family swaps accuracy. Other comparisons descriptive. Four clusters and generated labels limit inference.',
 performance='M8 workloads 5 shuffled fresh processes, first + 3 warmups then 30 counterbalanced pairs. Nearest rank tails, ns, median, CPU. No trimming. Profile separately. Local normalization reuse only with exact parity except durations.',
 gates='Future review if accuracy +3pp, automatic precision >= -1pp and coverage >= -5pp, no family below -10pp, median matching <=2x, paired lower bound >=0 and valid assignments. Optimization review if pooled median of workload speedups >1.05 and parity. Contract revision required for scoring. Never deploy.')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def raw(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))

def save(p,x):
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('x',encoding='utf8',newline='') as f:
        f.write(raw(x))

def read(p):
    return json.loads(p.read_bytes())

def table(p,rows):
    with p.open('x',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
        w.writeheader()
        for r in rows:
            w.writerow({k:raw(v) if isinstance(v,(dict,list)) else v for k,v in r.items()})

def start():
    d=ROOT/datetime.datetime.now(datetime.timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    d.mkdir(parents=True)
    save(d/'data/protocol.json',SPEC)
    print(d,sha(d/'data/protocol.json'))

if __name__=='__main__':
    start()
