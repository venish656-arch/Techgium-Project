"""Run via python -m t2.research.reproduce ACTION ROOT [--version V2] [--group D1]."""
import argparse
import concurrent.futures
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from .generator import make, digest, encoded

HERE = Path(__file__).parent
REVS = dict(V0='3dd0988fb9d3fe8e59c8dd3696efb381f064e099',
            V1='aaed09753e4a4af6e8851c49a640563634250491',
            V2='5432850216bd31c12359fdc5352a95b0cf80cab8')
MANIFEST = 'T2D_Dataset_Manifest.json'


def generate(root, smoke=False):
    seed = 7301 if smoke else 7300
    protocol = (HERE/'README.md').read_bytes()
    records = []
    for group in range(1,9):
        for i in ([1] if smoke else range(24)):
            g, ext, data = make(group,i,seed)
            ann = encoded(g)
            name = g['id']+'.'+ext
            records.append(dict(id=g['id'],file=name,annotation=digest(ann),input=digest(data),
                                family=g['family'],scope=g['scope'],rule=g['rule'],variant=g['variant']))
            for filename, payload in [(name,data),(g['id']+'.json',ann)]:
                path = root/'dataset'/filename
                if path.exists():
                    assert path.read_bytes()==payload
                else:
                    assert not (root/MANIFEST).exists()
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(payload)
    assert len({r['input'] for r in records})==len(records)
    for n,b in [('T2D_Evaluation_Protocol.md',protocol),
                (MANIFEST,encoded(dict(version='1.0',seed=seed,protocol=digest(protocol),
                                       generator=digest((HERE/'generator.py').read_bytes()),cases=records)))]:
        p=root/n
        if p.exists():
            assert p.read_bytes()==b
        else:
            p.write_bytes(b)
    print(len(records),'verified',digest((root/MANIFEST).read_bytes()))


def export(root, version):
    rev = REVS[version]
    dst=root/'exports'/version
    dst.mkdir(parents=True,exist_ok=True)
    archive=dst/'source.zip'
    if not archive.exists():
        subprocess.run(['git','archive','--format=zip','-o',str(archive),rev,'t2','shared'],check=True)
    with zipfile.ZipFile(archive) as z:
        assert z.comment.decode()==rev and z.testzip() is None
        z.extractall(dst)
    hashes={}
    for sub in ['t2','shared']:
        for p in (dst/sub).glob('*.py'):
            rel=p.relative_to(dst).as_posix()
            blob=subprocess.check_output(['git','show',rev+':ThreatForge/'+rel])
            assert p.read_bytes().replace(b'\r\n',b'\n')==blob.replace(b'\r\n',b'\n'),rel
            p.write_bytes(blob)
            hashes[rel]=digest(blob)
    return hashes


def run(root, versions, group='', repeat=False):
    frozen=json.loads((root/MANIFEST).read_bytes())
    assert digest((root/'T2D_Evaluation_Protocol.md').read_bytes())==frozen['protocol']
    assert digest((HERE/'generator.py').read_bytes())==frozen['generator']
    exe=Path(shutil.which('tesseract'))
    env=dict(python=platform.python_version(),cpu=platform.machine(),threads=os.cpu_count(),
             ocr=digest(exe.read_bytes()),eng=digest((Path(os.environ['TESSDATA_PREFIX'])/'eng.traineddata').read_bytes()),
             tesseract=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],
             packages={x.metadata['Name']:x.version for x in importlib.metadata.distributions()},
             worker=digest((HERE/'worker.py').read_bytes()),omp=1, revisions=REVS)
    path=root/'T2D_Environment.json'
    if path.exists():
        assert json.loads(path.read_bytes())==env, 'Environment changed: use a fresh run'
    else:
        path.write_bytes(encoded(env))
    for v in versions:
        (root/(v+'.json')).write_bytes(encoded(export(root,v)))

    def launch(v):
        args=[sys.executable,'-I','-B',str(HERE/'worker.py'),str(root),v,group,str(int(repeat))]
        index=root/('repeat' if repeat else 'predictions')/v/'progress.json'
        prior=json.loads(index.read_bytes()) if index.exists() and group else {}
        with (root/(v+'.log')).open('a') as log:
            subprocess.run(args,check=True,stdout=log,stderr=subprocess.STDOUT,
                           env=dict(os.environ,OMP_THREAD_LIMIT='1',PYTHONUTF8='1'))
        if prior:
            from .worker import save
            save(index,{**prior,**json.loads(index.read_bytes())})
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(launch,versions))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['generate','smoke','run','repeat','score'])
    ap.add_argument('root',type=Path)
    ap.add_argument('--version',choices=REVS)
    ap.add_argument('--group',default='')
    args=ap.parse_args()
    root=args.root.resolve()
    if args.action in ('generate','smoke'):
        generate(root,args.action=='smoke')
    if args.action in ('run','smoke','repeat'):
        run(root,[args.version] if args.version else list(REVS),args.group,args.action=='repeat')
    if args.action=='score':
        from .report import report
        report(root, group=args.group, version=args.version)
