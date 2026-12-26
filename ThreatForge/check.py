"""Run from the project root. No network, database or external tools for mock checks."""
import sys
from shared.models import Architecture, Plan, Results, Project, check_plan, check_results
from shared.samples import ROOT, sources, sample
from pydantic import ValidationError

def rejects(fn):
    try:
        fn()
    except (ValueError,ValidationError):
        return
    raise AssertionError('Expected rejection')

def shared():
    a=sample(Architecture)
    p=check_plan(a,sources(),sample(Plan))
    r=check_results(p,sample(Results))
    bad=a.model_dump()
    bad['interfaces'][0]['source_id']='C404'
    rejects(lambda:Architecture.model_validate(bad))
    bad=a.model_dump()
    bad['interfaces'][0]['interfaceId']='I1'
    rejects(lambda:Architecture.model_validate(bad))
    for field,value in [('score',95),('score','0.95'),('function_id','F2'),('interface_id','I404')]:
        bad=p.model_dump()
        bad['mappings'][0][field]=value
        rejects(lambda:check_plan(a,sources(),bad))
    bad=p.model_dump()
    bad['threats'][0]['risk']=1
    rejects(lambda:Plan.model_validate(bad))
    for field,value in [('case_id','K404'),('actual','ACCEPT')]:
        bad=r.model_dump()
        bad['results'][0][field]=value
        rejects(lambda:check_results(p,bad))
    print('Shared v1 OK | 3 fixtures and 9 negative checks')

def t2():
    from t2 import adapter
    a=Architecture.model_validate(adapter.extract('demo.png',(ROOT/'demo.png').read_bytes()))
    assert a.components and a.interfaces, 'No graph extracted from demo.png'
    print('T2',adapter.MODE,'|',len(a.components),'components,',len(a.interfaces),'interfaces')

def t3():
    from t3 import adapter
    a=sample(Architecture)
    p=check_plan(a,sources(),adapter.analyze(a.model_copy(deep=True),sources()))
    assert p.functions and p.threats and p.cases
    print('T3',adapter.MODE,'|',len(p.mappings),'mappings,',len(p.cases),'cases')

def t4():
    from t4 import adapter
    p=sample(Plan)
    r=check_results(p,adapter.validate(p.model_copy(deep=True)))
    print('T4',adapter.MODE,'|',len(r.results),'verdicts')

def t1():
    from t1.app import app
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        base='/api/v1/projects'
        files={'design':('demo.png',(ROOT/'demo.png').read_bytes(),'image/png'),
               'firmware':('demo.c',(ROOT/'demo.c').read_bytes(),'text/plain')}
        def ok(resp,status,stage,revision):
            assert resp.status_code==status,resp.text
            project=Project.model_validate(resp.json())
            assert (project.stage,project.revision)==(stage,revision)
            return project
        p=ok(client.post(base,files=files),201,'REVIEW',1)
        u=base+'/'+p.project_id
        assert client.get(base+'/missing').status_code==404
        assert client.get(u+'/report').status_code==409
        assert client.post(u+'/validate',json={'revision':1}).status_code==409
        body={'architecture':p.architecture.model_dump(),'revision':1}
        assert client.post(u+'/analyze',json={**body,'extra':True}).status_code==422
        p=ok(client.post(u+'/analyze',json=body),200,'ANALYZED',2)
        check_plan(p.architecture,sources(),p.plan)
        assert client.post(u+'/analyze',json=body).status_code==409
        p=ok(client.post(u+'/validate',json={'revision':2}),200,'VALIDATED',3)
        check_results(p.plan,p.validation)
        assert client.get(u+'/report').content.startswith(b'%PDF')
        assert ok(client.get(u),200,'VALIDATED',3)==p
        p=ok(client.post(u+'/analyze',json={**body,'revision':3}),200,'ANALYZED',4)
        assert p.validation is None and client.get(u+'/report').status_code==409
        print('T1 HTTP flow OK |',p.modes)
        if target=='release':
            assert set(p.modes.model_dump().values())=={'implemented'}, 'Remove every mock before the demo'
            assert p.plan.cases, 'Need at least one case'
            print('No mock flags. Review measured results and UI separately.')

if __name__=='__main__':
    target=sys.argv[1] if len(sys.argv)>1 else 'shared'
    if target not in ('shared','t1','t2','t3','t4','all','release'):
        raise SystemExit('Use shared, t1, t2, t3, t4, all or release')
    if not __debug__: raise SystemExit('Run with asserts enabled')
    shared()
    for task in (t2,t3,t4,t1):
        if target==task.__name__ or target in ('all','release'):
            task()
