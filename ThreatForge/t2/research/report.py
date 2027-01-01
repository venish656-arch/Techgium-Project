"""Offline recomputation from sealed input pairs and version-specific predictions."""
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean

import numpy as np

from .generator import digest
from .metrics import ATTRS, BINS, TEXT, bin_id, rates, ratio, score, symptoms
from .worker import reusable


def table(root, title, rows, empty_fields=()):
    fields=list(dict.fromkeys(key for row in rows for key in row)) or empty_fields
    with (root/('T2D_'+title+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fields)
        w.writeheader()
        w.writerows(rows)


def average(xs):
    xs=[x for x in xs if x is not None]
    return mean(xs) if xs else None


def bootstrap(pairs):
    """Cluster bootstrap of the case-weighted difference in success rates."""
    clusters=defaultdict(list)
    for family,delta in pairs:
        clusters[family].append(delta)
    if len(clusters)<10:
        return None,None
    values=list(clusters.values())
    idx=np.random.default_rng(7300).integers(len(values),size=(2000,len(values)))
    num=np.array(list(map(sum,values)))[idx].sum(axis=1)
    den=np.array(list(map(len,values)))[idx].sum(axis=1)
    return np.quantile(num/den,[.025,.975])


def confidence(tag,observations):
    total=len(observations)
    valid=[(x,y,z) for x,y,z in observations if x is not None]
    ece=0
    rows=[]
    for low in BINS:
        group=[item for item in valid if bin_id(item[0])==low]
        retained=[y for x,y,_ in valid if x>=low]
        n=len(group)
        hits=sum(y for _,y,_ in group)
        ece+=abs(sum(x for x,_,_ in group)-hits)
        rows.append(dict(**tag,lower=low,total=total,missing=total-len(valid),n=n,
                         mean_conf=average(x for x,_,_ in group),correct=hits,accuracy=ratio(hits,n),
                         wrong=n-hits,no_warning_wrong=sum(not y and not z for _,y,z in group),
                         recommended_review=total-len(retained),retained=len(retained),
                         coverage=ratio(len(retained),total),retained_correct=sum(retained),
                         retained_accuracy=average(retained)))
    for row in rows:
        row['heuristic_ece']=ratio(ece,len(valid))
    return rows


def aggregate(items):
    total=Counter()
    for item in items:
        total.update(item['counts'])
    return total


BASELINES = {'D3': 'clean', 'D5': '0'}


def report(root, *, group='', version=None, case_ids=None):
    """Require every selected record. Only explicit filters narrow the manifest."""
    def read(p):
        return json.loads((root/p).read_bytes())

    manifest=(root/'T2D_Dataset_Manifest.json').read_bytes()
    config=(root/'T2D_Environment.json').read_bytes()
    env=json.loads(config)
    cases=json.loads(manifest)['cases']
    scenarios, failures, perf, conf, summaries, macros = [],[],[],[],[],[]
    data={}
    versions=sorted(env['revisions'])
    if version is not None:
        if version not in versions:
            raise ValueError(f'Unknown version {version}')
        versions = [version]
    if group:
        cases = [r for r in cases if read('dataset/'+r['id']+'.json')['group'] == group]
    if case_ids is not None:
        wanted = set(case_ids)
        cases = [r for r in cases if r['id'] in wanted]
        if wanted != {r['id'] for r in cases}:
            raise ValueError('Unknown case in selection')
    if not cases or not versions:
        raise ValueError('Empty case or version selection')
    for v in versions:
        data[v]={}
        hashes=(root/(v+'.json')).read_bytes()
        progress=read(f'predictions/{v}/progress.json')
        for row in cases:
            name=row['id']
            path=root/'predictions'/v/(name+'.json')
            identity=digest(manifest+config+v.encode()+name.encode()+hashes)
            if not reusable(path,identity) or progress.get(name) != digest(path.read_bytes()):
                raise ValueError(f'Missing or invalid prediction: {v}/{name}')
            raw=root/'dataset'/row['file']
            ann=root/'dataset'/(name+'.json')
            assert digest(raw.read_bytes())==row['input'] and digest(ann.read_bytes())==row['annotation']
            g=json.loads(ann.read_bytes())
            output=json.loads(path.read_bytes())
            c,obs=score(g,output)
            r=rates(c)
            ext=raw.suffix[1:]
            medium= 'xml' if ext in ('xml','arxml') else 'pdf' if ext=='pdf' else 'image'
            tag=dict(version=v,case=name,group=g['group'],family=g['family'],scope=g['scope'],
                     rule=g['rule'],variant=g['variant'],format=ext,medium=medium)
            issues=symptoms(c,g)
            pred=output['prediction'] or {}
            item=dict(**tag,counts=c,scores=r,confidence=obs,ms=output['ms'],calls=output['calls'])
            data[v][name]=item
            scenarios.append(dict(**tag,status=output['status'],ms=item['ms'],calls=item['calls'],
                                  dimensions=g.get('dimensions'),nodes=len(g['components']),
                                  links=len(g['interfaces']),issues='|'.join(issues),
                                  **{**c,**{'rate_'+k:x for k,x in r.items()}}))
            for issue in issues:
                failures.append(dict(**tag,symptom=issue,input='dataset/'+row['file'],
                    expected='dataset/'+ann.name,prediction=path.relative_to(root).as_posix(),
                    warnings=pred.get('warnings'),error=output['error'],
                    investigation=advice(issue)))
        items=list(data[v].values())
        for medium in ['all','image','pdf','xml']:
            subset=[x for x in items if medium=='all' or x['medium']==medium]
            if not subset:
                continue
            times=[x['ms'] for x in subset]
            perf.append(dict(version=v,medium=medium,n=len(times),valid=sum(x['counts']['valid'] for x in subset),
                             calls=sum(x['calls'] for x in subset),mean=mean(times),minimum=min(times),
                             median=np.median(times),p90=np.percentile(times,90),p95=np.percentile(times,95),
                             maximum=max(times)))
        buckets=defaultdict(list)
        for x in items:
            rule=x['rule']
            bucket='strict' if rule=='exact' else 'reject' if rule=='reject' else 'topology' if rule=='topology' else 'review'
            for key in [bucket,bucket+'_'+x['scope'],bucket+'_'+x['group'],
                        bucket+'_'+x['group']+'_'+x['variant']]:
                buckets[key].append(x)
            if rule=='exact' and x['medium']!='xml':
                buckets['strict_visual'].append(x)
        for key,subset in sorted(buckets.items()):
            c=aggregate(subset)
            families=sorted({x['family'] for x in subset})
            tag=dict(version=v,subset=key,families=len(families))
            row=dict(**tag,**c)
            for metric,val in rates(c).items():
                row['rate_'+metric]=val
                means=[average(x['scores'][metric] for x in subset if x['family']==f) for f in families]
                macros.append(dict(**tag,metric=metric,defined=sum(m is not None for m in means),macro=average(means)))
            summaries.append(row)
            if key.startswith('strict'):
                conf.extend(confidence(tag,[o for x in subset for o in x['confidence']]))
    # Missing counts are zero. Undefined ratios stay blank.
    for block in (summaries,scenarios):
        keys=sorted(set().union(*(r.keys() for r in block)) |
                    {a+'_'+b for a in ATTRS for b in ('invented','unknown','wrong','absent','known',
                     'known_right','absent_right','known_missed','absent_missed')} |
                    {'status_unexpected','status_timeout','status_controlled','status_valid'})
        for row in block:
            for key in keys:
                row.setdefault(key,0)
    variations = []
    diagnostics = {}
    for v,items in data.items():
        bases = {}
        missing = []
        for item in items.values():
            group_id = item['group']
            if group_id in BASELINES and item['variant'] == BASELINES[group_id]:
                key = group_id, item['family']
                if key in bases:
                    raise ValueError(f'Ambiguous baseline for {key}')
                bases[key] = item
        for name,item in items.items():
            if item['group'] not in BASELINES:
                continue
            base = bases.get((item['group'], item['family']))
            if base is None:
                missing.append(name)
                continue
            variations.append(dict(version=v,case=name,family=item['family'],variant=item['variant'],
                                   baseline=base['case'],baseline_exact=base['counts']['exact'],
                                   variant_exact=item['counts']['exact'],
                                   change=item['counts']['exact']-base['counts']['exact'],
                                   **item['scores']))
        diagnostics[v] = dict(unavailable=len(missing), cases=missing)
    (root/'T2D_Transformation_Diagnostics.json').write_text(
        json.dumps(diagnostics, indent=2), encoding='utf8')
    table(root,'Transformations',variations,
          ['version','case','family','variant','baseline','baseline_exact','variant_exact','change',
           *rates(Counter())])
    table(root,'Scenario_Metrics',scenarios)
    table(root,'Overall_Metrics',summaries)
    table(root,'Macro',macros)
    table(root,'Performance',perf)
    table(root,'Confidence_Analysis',conf,
          confidence(dict(version=None,subset=None,families=None),[])[0].keys())
    table(root,'Failure_Taxonomy',failures,
          'version case group family scope rule variant format medium symptom input expected '
          'prediction warnings error investigation'.split())
    for title,starts in [('Component',('component','label','duplicates','ties')),
                         ('Interface',('directed','undirected','wrong_pair','unmapped','reversed','high_wrong','silent')),
                         ('OCR',tuple(k+'_'+s for k in TEXT for s in ['matched','all'])),
                         ('Metadata',ATTRS+('field',)),
                         ('Architecture',('exact','topology','usable','valid','review','reject','status','success','warn'))]:
        table(root,title+'_Metrics',[{k:x for k,x in row.items() if k in ('version','subset','families','cases')
                                      or k.removeprefix('rate_').startswith(starts)} for row in summaries])
    compare(root,data)
    for r in summaries:
        if r['subset']=='strict':
            print(r['version'],r['cases'],r['exact'],r['rate_component_f1'],r['rate_directed_f1'])


def advice(issue):
    if issue in ('extra node','unmatched node','node text'):
        return 'Inspect component crops and matching ambiguity before changing contour filters'
    if issue in ('missing link','extra link','wrong endpoints','reversal'):
        return 'Check mapped labels, then trace endpoints and arrow evidence'
    if issue in ATTRS:
        return 'Compare line crops against token reconstruction and raw OCR'
    return 'Inspect review coverage and controlled failure semantics'


def compare(root,data):
    deltas,summary,regressions=[],[],[]
    for a,b in combinations(sorted(data),2):
        for bucket in ['strict','review','topology','reject','all']:
            names=[n for n,x in data[a].items() if bucket=='all' or
                   bucket=={'exact':'strict','topology':'topology','reject':'reject'}.get(x['rule'],'review')]
            if not names:
                continue
            metrics=['ms'] if bucket=='all' else ['success']
            if bucket=='strict':
                metrics+=['component_f1','directed_f1','component_all_char_rate','component_all_word_rate',
                          'name','protocol','data_type','fields','topology','exact']
            for metric in metrics:
                vals=[]
                for n in names:
                    x,y=data[a][n],data[b][n]
                    left,right=[z['ms'] if metric=='ms' else z['scores'][metric] for z in (x,y)]
                    if left is None or right is None:
                        continue
                    diff=right-left
                    gain=-diff if metric=='ms' or metric.endswith('_rate') else diff
                    state='better' if gain>0 else 'worse' if gain<0 else 'same'
                    rec=dict(pair=a+'-'+b,subset=bucket,metric=metric,case=n,family=x['family'],
                             before=left,after=right,difference=diff,state=state)
                    deltas.append(rec)
                    vals.append(rec)
                    if state=='worse':
                        regressions.append(rec)
                if not vals:
                    continue
                lo,hi=bootstrap([(x['family'],x['difference']) for x in vals]) if metric=='success' else (None,None)
                delta=mean(x['difference'] for x in vals)
                summary.append(dict(pair=a+'-'+b,subset=bucket,metric=metric,paired=len(vals),
                    unavailable=len(names)-len(vals),mean_delta=delta,pp=delta*100 if metric!='ms' else None,
                    improved=sum(x['state']=='better' for x in vals),unchanged=sum(x['state']=='same' for x in vals),
                    regressed=sum(x['state']=='worse' for x in vals),low=lo,high=hi))
    fields = 'pair subset metric case family before after difference state'.split()
    table(root,'Paired_Differences',deltas,fields)
    table(root,'Algorithm_Comparison',summary,
          'pair subset metric paired unavailable mean_delta pp improved unchanged regressed low high'.split())
    table(root,'Regression_Cases',regressions,fields)
