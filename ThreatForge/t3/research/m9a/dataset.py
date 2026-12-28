"""Latent signals are resolved by declaration location, never by matching."""
import random, itertools, hashlib
from shared.models import Architecture, Source
from t3.parser import parse_sources
from t3.research.dataset import load as original
from t3.research.heldout.dataset import load as later
from .protocol import SPEC, raw, read, save, sha

WORDS = [
 'wheel_speed cabin_temperature battery_status indicator_state journey_distance oil_level seat_position brake_pressure lamp_current',
 'conveyor_state motor_heat production_count spindle_rate hopper_level batch_total machine_state line_pressure belt_speed',
 'energy_use meter_status storage_capacity active_power grid_voltage peak_demand panel_current charge_rate load_factor',
 'air_quality soil_temperature rain_depth wind_speed humidity_index dew_point dust_count solar_flux cloud_cover',
 'lighting_status room_temperature appliance_state occupancy_count fan_level door_position audio_level sleep_timer brightness_index',
 'soil_moisture irrigation_state greenhouse_heat water_level harvest_count pump_rate crop_height root_heat valve_position']
FAMILIES=['star','abbreviated chain','dual bus','sparse fan-in','contradictory ring',
          'parallel twins','mixed tree','split collectors','redundant channels','partial mesh']
PROTO=['CAN','UART','INTERNAL','JTAG']
TYPES=['uint16_t','int','float','uint8_t']
PIN='fb3182e821d1a04789e15321ec53e3593b4a0eddcc13bf6ff14e8faddef76810'

def generate(domain,k):
    rng=random.Random(7310+100*domain+k)
    key=f'D{domain+1:02}T{k:02}'
    n=[5,6,7,5,6,7,6,5,7,6][k]
    signals=rng.sample(WORDS[domain].split(),n)
    nodes=[dict(id='N'+str(j),name=signals[j%n].replace('_',' ')+' station') for j in range(n+1)]
    interfaces=[];decl=[];refs={}
    ids=rng.sample(range(100,999),n)
    for j,signal in enumerate(signals):
        a,b=signal.split('_')
        u,v=[(0,j+1),(j,j+1),(j%2,2+j%(n-1)),(j+1,0),(j,(j+1)%n),
             (j//2,j//2+1),(j//2,j+1),(j+1,j%2 if j>1 else n),
             (j%3,(j%3)+3),(j,(j+2)%n)][k]
        proto=PROTO[(j+domain+k)%4];typ=rng.choice(TYPES)
        params=[a+'_'+b] if j%3 else [b,'sample_tick']
        name=proto+' '+a+' '+b
        if k in (1,6,9) and j%2==0:name=a[:3]+' '+b[:3]
        if k in (2,5,8):name=b+' '+a
        if k==7:name='Report '+a+' '+b
        iid='I'+str(ids[j])
        x=dict(id=iid,name=name,source_id=f'N{u}',target_id=f'N{v}',protocol=proto,
               data_type=typ,fields=params,confidence=None)
        if k in (3,6,7,9):
            if j%2 or k==3:x['protocol']='UNKNOWN'
            if j%3==1 or k==9:x['fields']=[]
            if j%3==2 or k==7:x['data_type']=None
        if k in (4,8,9) and j%3==0:x['protocol']=PROTO[(PROTO.index(proto)+1)%4]
        if k==4 and j%3==1:x['data_type']='double'
        interfaces.append(x)
        kind='unique'
        if k in (2,4,6,7,9) and j==n-1:kind='null'
        if k in (5,8) and j==1:kind='multiple'
        if k in (3,9) and j==0:
            kind='insufficient'
            x.update(name='Reading',fields=[],protocol='UNKNOWN',data_type=None)
        refs[iid]=dict(kind=kind,targets=[])
        fn=[proto.lower()+'_'+signal,'read_'+signal,proto.lower()+a.title()+b.title(),
            signal,proto.lower()+'_'+signal,proto.lower()+'_'+b+'_'+a,
            proto.lower()+'_'+a[:3]+'_'+b,'report'+a.title()+b.title(),
            proto.lower()+'_'+signal,'get_'+a+'_'+b][k]
        if kind!='null':
            for _ in range(2 if kind=='multiple' else 1):
                decl.append((iid,fn,', '.join(typ+' '+p for p in params)))
        if j==2 and k in (1,2,5,6,8,9):
            decl.append((None,fn+'_mean',typ+' '+b))
    rng.shuffle(decl)
    sources=[]
    for pos,(iid,fn,args) in enumerate(decl):
        file=f'unit_{rng.randrange(10000,99999)}_{pos}.'+('cpp' if k in (2,7,9) else 'c')
        sources.append(Source(filename=file,text=f'void {fn}({args}) {{}}'))
        if iid and refs[iid]['kind']!='insufficient':refs[iid]['targets'].append([file,1,fn])
    arch=Architecture(version='1.0',components=nodes,interfaces=interfaces,warnings=[])
    fs=parse_sources(sources)
    found=[[f.filename,f.line,f.name] for f in fs]
    expected=[[s.filename,1,s.text.split('(')[0].split()[1]] for s in sources]
    row=dict(key=key,domain=key[:3],family=FAMILIES[k],arch=arch.model_dump(),
             sources=[s.model_dump() for s in sources],missing=[x for x in expected if x not in found])
    return row,refs

def freeze(d):
    if sha(d/'protocol.json')!=PIN:raise ValueError('protocol drift')
    signatures={}
    def capture(key,a,fs):
        signatures[key]={i.name.lower() for i in a.interfaces}|{f.name.lower() for f in fs}
    for _,key,a,_,fs,_ in original()[0]+later():capture('history'+key,a,fs)
    for name,ks in [('development',range(6)),('holdout',range(6,10))]:
        data=[];labels={}
        for domain,k in itertools.product(range(6),ks):
            row,ref=generate(domain,k)
            data.append(row);labels[row['key']]=ref
            a,s,fs=decode(row)
            capture(row['key'],a,fs)
        save(d/(name+'_inputs.json'),data)
        save(d/(name+'_references.json'),labels)
    scores=[(len(a&b)/len(a|b),i,j) for (i,a),(j,b) in itertools.combinations(signatures.items(),2)
            if not (i.startswith('history') and j.startswith('history'))]
    save(d/'duplicate_audit.json',dict(maximum=max(scores),near=[r for r in scores if r[0]>=.8]))
    save(d/'benchmark_manifest.json',{p.name:sha(p) for p in d.glob('*.json')})

def decode(row):
    a=Architecture.model_validate(row['arch'])
    s=list(map(Source.model_validate,row['sources']))
    return a,s,parse_sources(s)

def load(d,split):
    m=read(d/'benchmark_manifest.json')
    def get(name):
        if sha(d/name)!=m[name]:raise ValueError('changed '+name)
        return read(d/name)
    if sha(d/'protocol.json')!=PIN or get('protocol.json')!=SPEC:raise ValueError('protocol')
    labels=get(split+'_references.json')
    for row in get(split+'_inputs.json'):
        a,s,fs=decode(row)
        refs=labels[row['key']]
        index={(f.filename,f.line,f.name):f.id for f in fs}
        for v in refs.values():
            v['ids']=[index.get(tuple(t),'PARSE_MISS') for t in v['targets']]
        yield row,a,s,fs,refs
