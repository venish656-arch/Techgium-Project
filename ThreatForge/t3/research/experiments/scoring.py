"""Configurable research decisions. Never change shared Mapping status semantics."""
import math
import random
from copy import deepcopy
from munkres import Munkres
from t3.matcher import features, normalize_name, SCALE
from ..dataset import identity, require
from ..metrics import metrics

BASE = (.4,.3,.2,.1)
WEIGHTS = [BASE, (.25,)*4, (.6,.2,.1,.1), (.25,.5,.15,.1), (.25,.2,.45,.1),
           (.25,.2,.15,.4), (.45,.35,.1,.1), (.2,.3,.3,.2)]


def normalize(w):
    require(len(w)==4 and all(math.isfinite(x) and x>=0 for x in w), "invalid weights")
    total = math.fsum(w)
    require(total>0, "no active weights")
    return tuple(x/total for x in w)


ABLATIONS = [BASE] + [normalize([v if flag else 0 for v,flag in zip(BASE,mask)])
                      for mask in [(0,1,1,1),(1,0,1,1),(1,1,0,1),(1,1,1,0),
                                   (1,0,0,0)]] + [WEIGHTS[1],normalize((4,3,0,0)),normalize((*BASE[:3],0))]


def known(text):
    return bool(text and text.strip() and text.strip().upper() != "UNKNOWN")


def available(obj):
    return (bool(normalize_name(obj.name)), known(obj.protocol), known(obj.data_type),
            any(map(normalize_name, obj.fields)))


def score(i, f, weights=BASE, strategy="M0"):
    weights = normalize(weights)
    require(strategy in ("M0","M1","M2"), "unknown strategy")
    active = [x and y and w>0 for x,y,w in zip(available(i),available(f),weights)]
    values = features(i,f)
    terms = [weights[j]*values[k] for j,k in enumerate(("name","protocol","data_type","fields"))]
    if strategy == "M0":
        value = sum(terms)
    else:
        denom = math.fsum(w for w,on in zip(weights,active) if on)
        value = sum(t for t,on in zip(terms,active) if on)/denom if denom else 0.
    return round(value,4), sum(active)


def classify(s, evidence, threshold, strategy):
    if s is None:
        return "unmatched"
    if s < threshold or (strategy=="M2" and evidence<2):
        return "review"
    return "matched"


def solve(interfaces, functions, weights=BASE, strategy="M0", eligibility=.5, auto=.75):
    """Use the production cost convention with a configurable eligibility gate."""
    require(0 <= eligibility <= auto <= 1, "invalid thresholds")
    normalize(weights)
    rows = sorted(interfaces,key=lambda x:x.id)
    cols = sorted(functions,key=lambda x:x.id)
    pairs = [[score(i,f,weights,strategy) for f in cols] for i in rows]
    costs = [[SCALE-round(s*SCALE) if n and s>=eligibility else 2*SCALE
              for s,n in row]+[SCALE]*len(rows) for row in pairs]
    result = []
    for r,c in sorted(Munkres().compute(costs) if rows else []):
        f = cols[c] if c<len(cols) else None
        s,n = pairs[r][c] if f else (None,0)
        result.append(dict(interface=rows[r].id, function=f.id if f else None,
                           predicted=identity(f) if f else None, score=s, evidence=n,
                           eligible=sum(bool(k) and v>=eligibility for v,k in pairs[r]),
                           status=classify(s,n,auto,strategy)))
    return result


def evaluate(pool, **options):
    rows = []
    for d,key,a,_,fs,refs in pool:
        for r in solve(a.interfaces,fs,**options):
            ref = refs[r["interface"]]
            rows.append(dict(**r,scenario=d,architecture=key,reference=ref,correct=r["predicted"]==ref))
    return rows


def summarize(rows, **labels):
    return dict(**labels, **metrics(rows), eligible=sum(r["eligible"] for r in rows),
                false_null_links=sum(r["reference"] is None and not r["correct"] for r in rows))


def masked(pool, seed, fraction):
    """Nested random removals across complete interface-side optional cells."""
    copy = deepcopy(pool)
    slots = [(key,i,k) for _,key,a,*_ in copy for i in a.interfaces
             for k in ("protocol","data_type","fields")]
    random.Random(seed).shuffle(slots)
    removed = slots[:round(len(slots)*fraction)]
    for _,i,k in removed:
        setattr(i,k,dict(protocol="UNKNOWN",data_type=None,fields=[])[k])
    return copy, [f"{key}/{i.id}/{k}" for key,i,k in removed], len(slots)
