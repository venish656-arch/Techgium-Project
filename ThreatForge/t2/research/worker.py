"""One revision per isolated process. No annotation content supplied to extract."""
import hashlib
import json
import sys
import time
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,sort_keys=True,indent=2),encoding='utf8')
    tmp.replace(path)


def reusable(path, identity):
    try:
        obj=json.loads(path.read_bytes())
        return (obj['identity']==identity and obj['complete'] is True and
                isinstance(obj['ms'],(int,float)) and
                ((obj['status']=='valid' and isinstance(obj['prediction'],dict)) or
                 (obj['status'] in ('controlled','unexpected','timeout') and bool(obj['error']))))
    except (OSError,ValueError,KeyError,TypeError):
        return False


def main(root, v, group, repeat):
    src=root/'exports'/v
    sys.path.insert(0,str(src))
    start=time.perf_counter()
    import cv2
    import pytesseract
    from t2.adapter import extract
    from shared.models import Architecture
    cv2.setNumThreads(1)
    hashes=json.loads((root/(v+'.json')).read_bytes())
    for key,module in list(sys.modules.items()):
        if key.startswith(('t2.','shared.')):
            p=Path(module.__file__)
            rel=p.relative_to(src).as_posix()
            assert sha(p.read_bytes())==hashes[rel]
            print(v,rel,hashes[rel])
    print('imports seconds',time.perf_counter()-start)
    calls=0
    original=pytesseract.image_to_data

    def counted(*a,**kw):
        nonlocal calls
        calls+=1
        return original(*a,**kw)

    pytesseract.image_to_data=counted
    manifest=(root/'T2D_Dataset_Manifest.json').read_bytes()
    config=(root/'T2D_Environment.json').read_bytes()
    cases=json.loads(manifest)['cases']
    folder=root/('repeat' if repeat else 'predictions')/v
    folder.mkdir(parents=True,exist_ok=True)
    progress={}
    for row in cases:
        name=row['id']
        raw=(root/'dataset'/row['file']).read_bytes()
        assert sha(raw)==row['input']
        assert sha((root/'dataset'/(name+'.json')).read_bytes())==row['annotation']
        identity=sha(manifest+config+v.encode()+name.encode()+(root/(v+'.json')).read_bytes())
        path=folder/(name+'.json')
        if group and not name.startswith(group):
            continue
        if repeat and name not in ('D1-00','D1-03','D3-02','D5-01','D6-06','D8-00'):
            continue
        if not reusable(path,identity):
            calls=0
            pred=error=None
            status='valid'
            start=time.perf_counter()
            try:
                output=extract(row['file'],raw)
            except Exception as exc:
                ms=1000*(time.perf_counter()-start)
                error=type(exc).__name__+': '+str(exc)
                status='controlled' if isinstance(exc,ValueError) else 'unexpected'
                if isinstance(exc,TimeoutError):
                    status='timeout'
            else:
                ms=1000*(time.perf_counter()-start)
                pred=Architecture.model_validate(output).model_dump()
            save(path,dict(identity=identity,complete=True,version=v,id=name,status=status,
                           ms=ms,calls=calls,error=error,prediction=pred))
        progress[name]=sha(path.read_bytes())
        save(folder/'progress.json',progress)
        print(name,len(progress),flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2],sys.argv[3],int(sys.argv[4]))
