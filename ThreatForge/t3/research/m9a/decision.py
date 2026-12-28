import csv,sys
from statistics import median,mean
from .protocol import Path,read,save,sha,table,METHODS,GRID
from .run import PIN
from .selection import guard
from .dataset import load
from .stress import LEVELS

def recommend(x,y,ratio,low):
    if any(r[k]==None for r in [x,y] for k in ('auto_precision','coverage','accuracy')):
        return 'INSUFFICIENT_EVIDENCE',{}
    gates={'Accuracy +3 pp':y['accuracy']-x['accuracy']>=.03,
           'Automatic precision within 1 pp':y['auto_precision']>=x['auto_precision']-.01,
           'Coverage within 5 pp':y['coverage']>=x['coverage']-.05,
           'Family loss at most 10 pp':all(y['families'][k]['accuracy']>=v['accuracy']-.1 for k,v in x['families'].items()),
           'Median cost at most 2x':ratio<=2,'Lower bound nonnegative':low>=0}
    state='KEEP_CURRENT_PRODUCTION'
    if y['accuracy']<x['accuracy']:state='REGRESSION_DETECTED'
    elif all(gates.values()):state='RECOMMEND_SEPARATE_PRODUCTION_REVIEW'
    elif gates['Accuracy +3 pp']:state='PROMISING_RESEARCH_CANDIDATE'
    return state,gates

def build(d):
    guard(d/'data')
    if sha(d/'data/candidate_freeze.json')!=PIN:raise ValueError('candidate')
    for split in ['development','holdout']:list(load(d/'data',split))
    hashes=lambda folder:{p.name:sha(p) for p in (d/folder).iterdir()}
    if hashes('first')!=hashes('repeat'):raise ValueError('reproduction')
    data=read(d/'first/summary.json')
    key=data['selected']
    x,y=[next(r for r in data['holdout'] if r['method']==m) for m in ['A3',key]]
    times=[]
    for label in ['first','repeat']:
        front=read(d/('timing_'+label)/'frontier.json')
        cost={z['method']:z['median'] for z in front}
        ratio=cost[key]/cost['A3']
        state,gates=recommend(x,y,ratio,data['ci']['accuracy']['low'])
        times.append(dict(front=front,ratio=ratio,state=state,gates=gates))
    perf=read(d/'perf/summary.json')
    combos=[]
    for a in perf:
        if a['stage']=='O0':
            b=next(q for q in perf if q['size']==a['size'] and q['stage']=='O1')
            combos.append(dict(size=a['size'],baseline=a['median'],optimized=b['median'],p95=a['p95'],
                fast95=b['p95'],speed=a['median']/b['median'],reduction=1-b['median']/a['median']))
    speed=median(x['speed'] for x in combos)
    result=dict(times=times,speed=speed,optimization=combos,
        performance='RECOMMEND_SEPARATE_PRODUCTION_REVIEW' if speed>1.05 else 'KEEP_CURRENT_PRODUCTION',
        review='INSUFFICIENT_EVIDENCE',missing='PROMISING_RESEARCH_CANDIDATE',
        contract='KEEP_CURRENT_PRODUCTION')
    save(d/'recommendation.json',result)
    save(d/'manifests/reproduction.json',dict(equal=hashes('first'),freeze=hashes('data'),
         exclusions='Independent clocks, host, Git state, PDF and browser rasterization. Both timing decisions retained.'))
    samples=[read(d/f'perf/session{j}.json') for j in range(5)]
    profile=list(csv.DictReader((d/'perf/profile.csv').open()))
    data.update(result=result,methods=METHODS,grid=GRID,perf=perf,profile=profile,
        env=read(d/'perf/environment.json'),samples=[x for s in samples for x in s['rows'] if x['stage'] in ('O0','O1')],
        family=read(d/'data/family_folds.json'),domain=read(d/'data/domain_folds.json'))
    curve={}
    for m in METHODS:
        curve[m]=[]
        for level in LEVELS:
            v=[r for r in data['stress']['rows'] if r['method']==m and r['level']==level and r['condition']=='nested']
            curve[m].append({k:mean(r[k] for r in v if r[k]!=None) if any(r[k]!=None for r in v) else None
                for k in ['level','accuracy','removed','mass','auto_precision','coverage','review_rate','wrong_auto','retained','introduced']})
    data['curve']=curve
    save(d/'research_summary.json',data)
    print(times[0]['state'],speed,len(hashes('first')))

if __name__=='__main__':build(Path(sys.argv[1]))
