"""Single-worker local reference API. Replace the in-memory store in T1."""
import io
from threading import RLock
from uuid import uuid4
from fastapi import FastAPI, File, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from reportlab.pdfgen.canvas import Canvas
from shared.models import (Project, Review, Run, Architecture, Source,
                           Modes, check_plan, check_results, Problem)
from shared.samples import ROOT, sources
from t2 import adapter as t2
from t3 import adapter as t3
from t4 import adapter as t4

app = FastAPI(title='ThreatForge',version='1.0',responses={k:{'model':Problem} for k in (404,409,422)})
store = {}
lock = RLock()
base = '/api/v1/projects'
item = base+'/{project_id}'

class Fault(Exception):
    def __init__(self,status,code,message):
        self.data = dict(status_code=status,content=dict(code=code,message=message))

@app.exception_handler(Fault)
async def fault(req, exc):
    return JSONResponse(**exc.data)

@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    issue = exc.errors()[0]
    return JSONResponse(status_code=422,content=dict(code='INVALID_INPUT',message=str(issue['loc'])+' '+issue['msg']))

@app.exception_handler(ValueError)
async def bad_module(req, exc):
    return JSONResponse(status_code=422,content=dict(code='INVALID_DATA',message='Check input and module contracts.'))

def get(project_id, rev=None):
    if project_id not in store:
        raise Fault(404,'UNKNOWN_PROJECT','Create a project first.')
    p,src=store[project_id]
    if rev is not None and p.revision!=rev:
        raise Fault(409,'STALE','Reload the project.')
    return p,src

def read(f):
    buf=f.file.read(5_000_001)
    if not buf or len(buf)>5_000_000:
        raise Fault(422,'SIZE','Expected 1 to 5000000 bytes per file.')
    return buf

@app.post(base,status_code=201)
def create(design: UploadFile=File(...), firmware: list[UploadFile]=File(...)) -> Project:
    name=design.filename or ''
    if not name.lower().endswith(('.png','.jpg','.jpeg','.pdf','.arxml','.xml')) or not 1<=len(firmware)<=10:
        raise Fault(422,'FILES','Choose one design and one to ten sources.')
    buf=read(design)
    src=[Source(filename=f.filename,text=read(f).decode('utf-8-sig')) for f in firmware]
    if len({s.filename.lower() for s in src})!=len(src):
        raise Fault(422,'DUPLICATE','Use unique source names.')
    if t2.MODE=='mock' and buf not in [(ROOT/n).read_bytes() for n in ('demo.png','demo.pdf')]:
        raise Fault(422,'MOCK_DESIGN','Use the supplied diagram with the T2 mock.')
    if t3.MODE=='mock' and [(s.filename,s.text.splitlines()) for s in src]!=[(s.filename,s.text.splitlines()) for s in sources()]:
        raise Fault(422,'MOCK_SOURCE','Use demo.c with the T3 mock.')
    arch=Architecture.model_validate(t2.extract(name,buf))
    p=Project(version='1.0',project_id='P'+uuid4().hex, revision=1,stage='REVIEW',
              modes=Modes(t2=t2.MODE,t3=t3.MODE,t4=t4.MODE),architecture=arch,plan=None,validation=None)
    with lock:
        store[p.project_id]=(p,src)
    return p

@app.get(item)
def show(project_id:str)->Project:
    with lock:
        return get(project_id)[0]

@app.post(item+'/analyze')
def analyze(project_id:str,body:Review)->Project:
    with lock:
        p,src=get(project_id,body.revision)
        a=body.architecture
        if not a.interfaces:
            raise Fault(422,'REVIEW','Add at least one reviewed interface.')
        if t3.MODE=='mock' and {i.id for i in a.interfaces}!={'I1','I2'}:
            raise Fault(422,'MOCK_PLAN','The T3 mock requires I1 and I2. Test other designs in T2 directly.')
        plan=check_plan(a,src,t3.analyze(a.model_copy(deep=True),[s.model_copy(deep=True) for s in src]))
        new=Project(**{**p.model_dump(),'revision':p.revision+1,'stage':'ANALYZED',
                       'architecture':a,'plan':plan,'validation':None})
        store[project_id]=(new,src)
        return new

@app.post(item+'/validate')
def validate(project_id:str,body:Run)->Project:
    with lock:
        p,src=get(project_id,body.revision)
        if p.plan is None:
            raise Fault(409,'ORDER','Analyze the reviewed architecture first.')
        result=check_results(p.plan,t4.validate(p.plan.model_copy(deep=True)))
        new=Project(**{**p.model_dump(),'revision':p.revision+1,'stage':'VALIDATED','validation':result})
        store[project_id]=(new,src)
        return new

@app.get(item+'/report',response_class=Response,responses={200:{'content':{'application/pdf':{}}}})
def report(project_id:str):
    with lock:
        p,_=get(project_id)
    if p.validation is None:
        raise Fault(409,'ORDER','Validate first.')
    out=io.BytesIO()
    pdf=Canvas(out)
    pdf.drawString(42,780,'ThreatForge | Local simulation | Summary only')
    pdf.drawString(42,750,p.project_id+' / revision '+str(p.revision))
    pdf.drawString(42,720,str(p.modes))
    if 'mock' in p.modes.model_dump().values():
        pdf.drawString(42,690,'MOCK DATA INCLUDED - no performance or security claim.')
    pdf.drawString(42,660,'Cases returned: '+str(len(p.validation.results)))
    pdf.save()
    return Response(out.getvalue(),media_type='application/pdf')
