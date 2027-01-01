"""Counts are additive. Only matched endpoint pairs enter conditional results."""
from collections import Counter, defaultdict, deque

from munkres import Munkres
from rapidfuzz.distance import Levenshtein

ATTRS = ('name', 'protocol', 'data_type', 'fields')
BINS = (0, .5, .7, .85, .95)
OBJECTS = ('component','label','directed','undirected','field')
TEXT = ('component','interface','technical')


def ratio(n,d):
    return n/d if d else None


def bin_id(c):
    if c is None:
        return None
    return max(x for x in BINS if x <= c)


def match(expected, predicted):
    """Positive weight only at >=50% similarity, zero-weight dummy matches allowed."""
    if not expected or not predicted:
        return {}, 0
    a,b = [sorted(items,key=lambda x:x['id']) for items in (expected,predicted)]
    matrix = []
    ties = 0
    for ref in a:
        scores = [Levenshtein.normalized_similarity(ref['name'],p['name']) for p in b]
        ties += int(max(scores)>=.5 and scores.count(max(scores))>1)
        matrix.append([100000-round(s*100000) if s>=.5 else 100000 for s in scores])
    pairs = Munkres().compute(matrix)
    return {b[j]['id']:a[i]['id'] for i,j in pairs if matrix[i][j]<100000}, ties


def count_text(c, kind, target, output):
    for scope in ['all','matched']:
        if output is None and scope=='matched':
            continue
        key=kind+'_'+scope+'_'
        c[key+'n']+=1
        c[key+'exact']+=int(target==output)
        for unit,x,y in [('char',target,output or ''),('word',target.split(),(output or '').split())]:
            c[key+unit+'s']+=len(x)
            c[key+unit+'_edits']+=Levenshtein.distance(x,y)


def technical(edge):
    return ' '.join(filter(None,[edge['protocol'],edge['data_type'],*edge['fields']]))


def review(rule,p):
    if not p:
        return False
    msg=' '.join(p['warnings']).lower()
    links=p['interfaces']
    if rule in ('plain','double','unresolved'):
        return not links and any(k in msg for k in ('ambiguous','arrowhead','unresolved','skipped'))
    if rule=='unclear':
        return bool(links) and all(not e['data_type'] and not e['fields'] for e in links) and 'type' in msg
    terms={'empty':['missing ocr label','review component'], 'unsupported':['unsupported','delegation'],
           'note':['rectangle','annotation'],'unrelated':['rectangle','annotation']}
    return any(k in msg for k in terms.get(rule,[]))


def score(g,result):
    p=result['prediction'] or dict(components=[],interfaces=[],warnings=[])
    nodes,edges=g['components'],g['interfaces']
    got,links=p['components'],p['interfaces']
    c=Counter(cases=1,valid=int(result['status']=='valid'),warned=int(bool(p['warnings'])),
              warnings=len(p['warnings']))
    c['status_'+result['status']]=1
    mapping,c['ties']=match(nodes,got)
    labels={mapping[x['id']]:x['name'] for x in got if x['id'] in mapping}
    correct=set()
    for node in nodes:
        label=labels.get(node['id'])
        count_text(c,'component',node['name'],label)
        if node['name']==label:
            correct.add(node['id'])
    c['duplicates']=len(got)-len({x['name'] for x in got})

    def endpoints(e):
        return e['source_id'],e['target_id']

    def predicted(e):
        return tuple(mapping.get(x,'?'+x) for x in endpoints(e))

    def undirected(pairs):
        return Counter(tuple(sorted(pair)) for pair in pairs)

    exp=Counter(map(endpoints,edges))
    obs=Counter(map(predicted,links))
    directed=sum((exp & obs).values())
    both=sum((undirected(exp.elements()) & undirected(obs.elements())).values())
    c['reversed']=both-directed
    c['wrong_pair']=sum(1 for a,b in map(predicted,links)
                        if not a.startswith('?') and not b.startswith('?')
                        and (a,b) not in exp and (b,a) not in exp)
    c['unmapped_edges']=sum(any(x.startswith('?') for x in predicted(e)) for e in links)
    queue=defaultdict(deque)
    for j,e in enumerate(links):
        queue[predicted(e)].append(j)
    ok=set()
    field_tp=0
    for edge in edges:
        key=endpoints(edge)
        idx=queue[key].popleft() if queue[key] else None
        found=links[idx] if idx is not None else None
        count_text(c,'interface',edge['name'],found['name'] if found else None)
        count_text(c,'technical',technical(edge),technical(found) if found else None)
        if found and set(key)<=correct:
            c['usable']=1
        if found:
            field_tp+=sum((Counter(edge['fields']) & Counter(found['fields'])).values())
        for attr in ATTRS:
            expected=edge[attr]
            absent=expected in (None,'UNKNOWN',[])
            prefix=attr+('_absent' if absent else '_known')
            c[prefix]+=1
            if not found:
                c[prefix+'_missed']+=1
            elif found[attr]==expected:
                c[attr+'_exact']+=1
                c[prefix+'_right']+=1
            elif absent:
                c[attr+'_invented']+=1
            elif found[attr] in (None,'UNKNOWN',[]):
                c[attr+'_unknown']+=1
            else:
                c[attr+'_wrong']+=1
        if found and all(found[k]==edge[k] for k in ATTRS):
            ok.add(idx)
    for name,tp,n,m in [('component',len(mapping),len(nodes),len(got)),
                        ('label',len(correct),len(nodes),len(got)),
                        ('directed',directed,len(edges),len(links)),
                        ('undirected',both,len(edges),len(links)),
                        ('field',field_tp,sum(len(e['fields']) for e in edges),
                         sum(len(e['fields']) for e in links))]:
        c[name+'_tp']=tp
        c[name+'_fp']=m-tp
        c[name+'_fn']=n-tp
    c['topology']=int(c['valid'] and len(nodes)==len(mapping)==len(got)
                      and directed==len(edges)==len(links))
    c['exact']=int(c['topology'] and len(correct)==len(nodes) and len(ok)==len(edges))
    c['review']=int(review(g['rule'],result['prediction']))
    c['reject']=int(result['status']=='controlled')
    metric={'exact':'exact','topology':'topology','reject':'reject'}.get(g['rule'],'review')
    c['success']=c[metric]
    conf=[(e['confidence'],int(j in ok),c['warned']) for j,e in enumerate(links)]
    c['high_wrong']=sum(x is not None and x>=.85 and not y for x,y,_ in conf)
    c['silent_wrong']=sum(not y and not z for _,y,z in conf)
    c['silent_case']=int(not c['success'] and not c['warned'])
    return c,conf


def rates(c):
    out={k:ratio(c[k],c['cases']) for k in
         ('valid','topology','exact','usable','warned','review','reject','success')}
    for obj in OBJECTS:
        t,f,n=[c[obj+'_'+key] for key in ('tp','fp','fn')]
        out[obj+'_precision']=ratio(t,t+f)
        out[obj+'_recall']=ratio(t,t+n)
        out[obj+'_f1']=ratio(2*t,2*t+f+n)
    for attr in ATTRS:
        out[attr]=ratio(c[attr+'_exact'],c['directed_tp']+c['directed_fn'])
        out[attr+'_conditional']=ratio(c[attr+'_exact'],c['directed_tp'])
    for kind in TEXT:
        for scope in ('all','matched'):
            prefix=kind+'_'+scope+'_'
            out[prefix+'accuracy']=ratio(c[prefix+'exact'],c[prefix+'n'])
            for u in ('char','word'):
                out[prefix+u+'_rate']=ratio(c[prefix+u+'_edits'],c[prefix+u+'s'])
    return out


def symptoms(c,g):
    if c['success']:
        return []
    flags={'component_fn':'unmatched node','component_fp':'extra node',
           'directed_fn':'missing link','directed_fp':'extra link','wrong_pair':'wrong endpoints',
           'reversed':'reversal','high_wrong':'high confidence error','status_unexpected':'exception',
           'status_timeout':'timeout','status_controlled':'rejected'}
    issues=[label for key,label in flags.items() if c[key]]
    if c['component_tp']>c['label_tp']:
        issues.append('node text')
    for attr in ATTRS:
        if c['directed_tp']>c[attr+'_exact']:
            issues.append(attr)
    return issues or ['review or rejection failure']
