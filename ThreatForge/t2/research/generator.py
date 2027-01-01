"""Independent specifications in pre-transform pixel coordinates."""
import hashlib
import json
import random
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import fitz
import numpy as np


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return json.dumps(obj, sort_keys=True, indent=2).encode()


def validate(g):
    nodes = {c['id'] for c in g['components']}
    assert len(nodes) == len(g['components'])
    for e in g['interfaces']:
        assert {e['source_id'], e['target_id']} <= nodes
        assert e['source_id'] != e['target_id']
    for x, y, w, h in g.get('boxes', []):
        assert x > 0 and y > 0 and x+w < g['canvas'][0] and y+h < g['canvas'][1]


def structured(g, i):
    if i >= 20:
        g.update(scope='invalid', rule='reject', components=[], interfaces=[])
        return [b'', b'<AUTOSAR>', b'<OTHER/>', b'bad xml'][i-20]
    root = ET.Element('AUTOSAR')
    add = ET.SubElement

    def child(parent, tag, value):
        add(parent, tag).text = value

    for c in g['components']:
        name = c['name']
        typ = add(root, 'APPLICATION-SW-COMPONENT-TYPE')
        child(typ, 'SHORT-NAME', name+'Type')
        ports = add(typ, 'PORTS')
        for kind in 'PR':
            port = add(ports, kind+'-PORT-PROTOTYPE')
            child(port, 'SHORT-NAME', kind+'Link')
        proto = add(root, 'SW-COMPONENT-PROTOTYPE')
        child(proto, 'SHORT-NAME', name)
        child(proto, 'TYPE-TREF', '/'+name+'Type')
    names = {c['id']:c['name'] for c in g['components']}
    for e in g['interfaces']:
        link = add(root, 'ASSEMBLY-SW-CONNECTOR')
        child(link, 'SHORT-NAME', e['name'])
        if i % 4:
            link.set('protocol', e['protocol'])
            child(link, 'DATA-TYPE', e['data_type'])
            child(link, 'FIELD', e['fields'][0])
        else:
            e.update(protocol='UNKNOWN', data_type=None, fields=[])
        for role, key in [('PROVIDER','source_id'), ('REQUESTER','target_id')]:
            ref = add(link, role+'-IREF')
            name = names[e[key]]
            if i in (16,17) and role == 'REQUESTER':
                name = 'Absent'
            child(ref, 'CONTEXT-COMPONENT-REF', '/'+name)
            child(ref, 'TARGET-'+role[0]+'-PORT-REF', '/'+name+'Type/'+role[0]+'Link')
    if i >= 16:
        if i >= 18:
            add(root, 'DELEGATION-SW-CONNECTOR')
        else:
            g['interfaces'] = []
        g.update(rule='unsupported' if i >= 18 else 'unresolved', scope='xml-review')
    if i % 3:
        prefix = ['','ar','ns'][i%3]
        root.set('xmlns:'+prefix, 'http://autosar.org/schema/r4.0')
        for element in root.iter():
            element.tag = prefix+':'+element.tag
    raw = ET.tostring(root)
    assert ET.fromstring(raw).tag.endswith('AUTOSAR')
    return raw


def make(group, i, master=7300):
    family = i//4 if group in (3,5) else i
    fid = f'D{group}F{family:02}'
    seed = int(digest(f'{master}-{fid}'.encode())[:8], 16)
    rand = random.Random(seed)
    variant = 'clean'
    scope = 'supported'
    if group == 2:
        variant = ['shift','variable','wide','tight','isolated','vertical'][i//4]
    if group == 3:
        variant = ['clean'] + []
        variant = (variant + [['75','50','40'], ['jpeg','blur','noise'],
                              ['contrast','thin','smallfont']][family%3])[i%4]
    if group == 4:
        variant = 'thinframe thickframe edge nested blank near note empty margin isolated large unrelated'.split()[i%12]
    if group == 5:
        variant = str(90*(i%4))
    if group == 6:
        variant = 'metadata'
    if group == 7:
        variant = 'multiline vertical shift plain double sparse parallel empty enclosure many cross unclear'.split()[i%12]
    if group == 8:
        variant = 'structured'
    if group in (3,4,5):
        scope = 'robustness'
    if group == 7 or variant == 'vertical':
        scope = 'exploratory'
    if group == 8:
        scope = 'xml'
    rule = 'exact'
    if variant in ('plain','double','empty','note','unrelated','unclear'):
        scope, rule = 'ambiguous', variant
    n = 2
    if group in (1,2,8) or variant in ('shift','isolated','many'):
        n = [2,3,4,3][family%4]
    if variant == 'many':
        n = 5
    if variant == 'isolated':
        n = 3
    if variant == 'cross':
        n = 4
    if variant == 'vertical':
        n = 2
    words = rand.sample('Thermal Power Signal Charge Optical Battery Rotor Motion Timing Level Audio Flow Light Pulse Matrix Logic Radar Climate Fan Motor'.split(), n)
    nouns = rand.sample('Monitor Console Unit Display Recorder Panel Bridge Relay Module Filter Buffer Sensor Station Switch Meter'.split(), n)
    labels = [a+' '+b for a,b in zip(words,nouns)]
    if group == 8:
        labels = [s.replace(' ','') for s in labels]
    if variant == 'empty':
        labels[0] = ''
    nodes = [dict(id=f'N{j}',name=s) for j,s in enumerate(labels)]
    pairs = [(j,j+1) for j in range(n-1)]
    if variant == 'isolated':
        pairs.pop()
    if variant == 'parallel':
        pairs *= 2
    if variant == 'cross':
        pairs = [(0,3),(2,1)]
    edges = []
    for j,(a,b) in enumerate(pairs):
        if (family+j)%2:
            a,b = b,a
        protocol = 'CAN UART JTAG INTERNAL UNKNOWN'.split()[(family+j)%(5 if group==6 else 4)]
        typ = 'uint8_t uint16_t uint32_t int8_t int16_t int32_t float double bool'.split()[(family+2*j)%9]
        signal = rand.choice('Flux Drift Phase Bias Mode Count Rate Load Heat Span State Gain Offset Echo Angle'.split())
        fields = [signal.lower()]
        if group == 6:
            fields = [['r2'],['raw_id'],['valX'],['low','high'],[],['tick']][i%6]
            if i%6 == 5:
                typ, fields = None, []
        if variant in ('sparse','unclear','cross','parallel','vertical'):
            typ, fields = None, []
        title = (protocol+' ' if protocol!='UNKNOWN' else '')+signal
        if group == 8:
            title = signal+str(j)
        if variant in ('parallel','cross','vertical'):
            title,protocol = '', 'UNKNOWN'
            rule,scope = 'topology','exploratory'
        edges.append(dict(source_id=f'N{a}',target_id=f'N{b}',name=title,
                          protocol=protocol,data_type=typ,fields=fields))
    g = dict(id=f'D{group}-{i:02}',group=f'D{group}',family=fid,seed=seed,variant=variant,
             scope=scope,rule=rule,components=nodes,interfaces=edges,
             difficulty='standard' if scope in ('supported','xml') else 'challenge')
    if group == 8:
        raw = structured(g,i)
        validate(g)
        return g, 'xml' if i%2 else 'arxml', raw

    margin = 9 if variant=='margin' else rand.randint(42,75)
    gap = {'tight':288,'wide':520}.get(variant,rand.randrange(340,426))
    widths = [rand.randrange(300,365) for _ in labels]
    if variant == 'large':
        widths[0] = 525
    boxes = []
    x = margin
    for j,w in enumerate(widths):
        h = rand.randrange(152,189)
        cy = 210 + (rand.randint(-35,35) if variant in ('shift','variable') else 0)
        boxes.append((x,cy-h//2,w,h))
        x += w+gap
    W,H = x-gap+margin,420
    if variant == 'vertical':
        W,H = 500,810
        boxes = [(65,50,370,160),(65,600,370,160)]
    if variant == 'cross':
        W,H = 1250,680
        boxes = [(60,60,335,160),(855,60,335,160),(60,450,335,160),(855,450,335,160)]
    g.update(canvas=[W,H],boxes=boxes,arrows=[],text=[],distractions=[])
    im = np.full((H,W,3),255,np.uint8)
    font = .61 if variant=='smallfont' else .78
    stroke = 1 if variant=='thin' else 2

    def label(s,cx,y,left,right,top,bottom):
        if not s:
            return
        (w,h),desc = cv2.getTextSize(s,0,font,stroke)
        x = cx-w//2
        assert left+3<x and x+w<right-3 and top+2<y-h and y+desc<bottom-2, (s,g['id'])
        cv2.putText(im,s,(x,y),0,font,0,stroke,cv2.LINE_AA)
        g['text'].append([s,x,y-h,w,h+desc])

    def distraction(rect,thick):
        x,y,w,h = rect
        cv2.rectangle(im,(x,y),(x+w,y+h),0,thick)
        g['distractions'].append(rect)

    if variant in ('thinframe','thickframe','edge','nested'):
        k = 2 if variant=='edge' else 14
        distraction([k,k,W-1-2*k,H-1-2*k],6 if variant=='thickframe' else 1)
        if variant=='nested':
            distraction([26,26,W-53,H-53],2)
    if variant in ('blank','near','note','unrelated','enclosure'):
        pos = 68 if variant=='near' else 15
        distraction([W//2-80,pos,160,54],2)
        if variant in ('note','unrelated'):
            label('Rev B',W//2,pos+35,W//2-80,W//2+80,pos,pos+54)
        if variant=='enclosure':
            distraction([margin-22,86,W-2*margin+44,250],2)
    for (x,y,w,h),name in zip(boxes,labels):
        cv2.rectangle(im,(x,y),(x+w,y+h),0,3)
        lines = name.split() if variant=='multiline' else [name]
        for j,line in enumerate(lines):
            label(line,x+w//2,y+h//2+8+38*j-19*(len(lines)-1),x,x+w,y,y+h)
    for j,e in enumerate(edges):
        a,b = [boxes[int(e[k][1:])] for k in ('source_id','target_id')]
        if variant=='vertical':
            p,q = (250,219),(250,591)
            if a[1]>b[1]:
                p,q = q,p
        else:
            left,right = sorted([a,b])
            delta = (j*76-38) if variant=='parallel' else 0
            p = (left[0]+left[2]+9, left[1]+left[3]//2 if variant=='cross' else 210+delta)
            q = (right[0]-9, right[1]+right[3]//2 if variant=='cross' else 210+delta)
            if a!=left:
                p,q = q,p
        g['arrows'].append([p,q])
        if variant=='plain':
            cv2.line(im,p,q,0,2)
        else:
            cv2.arrowedLine(im,p,q,0,stroke,tipLength=.05)
            if variant=='double':
                cv2.arrowedLine(im,q,p,0,stroke,tipLength=.05)
        if e['name'] and variant not in ('plain','double'):
            l,r = sorted((p[0],q[0]))
            label(e['name'],(l+r)//2,170,l,r,128,190)
            meta = ' '.join(filter(None,[e['data_type'],*e['fields']]))
            label('???' if variant=='unclear' else meta,(l+r)//2,268,l,r,231,296)
    if variant in ('plain','double'):
        g['interfaces'] = []
    validate(g)
    for (p,q),e in zip(g['arrows'],edges):
        def ink(t):
            x,y=t
            return np.count_nonzero(im[y-12:y+13,x-12:x+13,0]<128)
        if variant=='plain':
            assert ink(p)==ink(q) and not (im[198:208,p[0]:p[0]+1]<100).any()
        elif variant!='double':
            assert ink(q)>ink(p)
    if variant.isdigit() and group==5:
        im = np.rot90(im,-int(variant)//90).copy()
    if group==3 and variant.isdigit():
        im = cv2.resize(im,None,fx=int(variant)/100,fy=int(variant)/100,interpolation=cv2.INTER_AREA)
    if variant=='blur':
        im = cv2.GaussianBlur(im,(5,5),1.2)
    if variant=='noise':
        im = np.clip(im.astype(float)+np.random.default_rng(seed).normal(0,9,im.shape),0,255).astype('uint8')
    if variant=='contrast':
        im = (im*.45+95).astype('uint8')
    H,W = im.shape[:2]
    g['dimensions'] = [W,H]
    ext = 'jpg' if variant=='jpeg' else 'png'
    raw = cv2.imencode('.'+ext,im,[cv2.IMWRITE_JPEG_QUALITY,45] if ext=='jpg' else [])[1].tobytes()
    assert cv2.imdecode(np.frombuffer(raw,np.uint8),1).shape==im.shape
    if group==1 and i%4==3:
        ext='pdf'
        with fitz.open() as doc:
            page=doc.new_page(width=W/2,height=H/2)
            page.insert_image(page.rect,stream=raw)
            raw=doc.tobytes(no_new_id=True)
        with fitz.open(stream=raw,filetype='pdf') as doc:
            pix=doc[0].get_pixmap(matrix=fitz.Matrix(2,2))
            assert (pix.width,pix.height)==(W,H)
    return g, ext, raw
