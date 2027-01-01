"""Verify regenerated dataset, prediction repeat subset and deterministic summaries."""
import json
import sys
from collections import Counter
from pathlib import Path

from .generator import digest, encoded
from .report import report
from .reproduce import generate, REVS


def verify(root):
    generate(root)
    read=lambda p: json.loads(p.read_bytes())
    specs=[read(p) for p in sorted((root/'dataset').glob('*.json'))]
    families={}
    signatures=set()
    for s in specs:
        if s['rule']=='reject':
            continue
        key=digest(encoded([s['components'],s['interfaces']]))
        assert families.setdefault(s['family'],key)==key
        signatures.add(key)
    print('non-invalid families',len(families),'distinct semantic specs',len(signatures))
    print(Counter((s['scope'],s['rule']) for s in specs))
    assert len(signatures)==len(families)
    repeated=[]
    for version in REVS:
        for p in sorted((root/'repeat'/version).glob('D*.json')):
            trial=read(p)
            ref=read(root/'predictions'/version/p.name)
            equal=all(trial[k]==ref[k] for k in ('identity','status','error','prediction','calls'))
            repeated.append(dict(version=version,case=p.stem,identical=equal,
                                 ms=trial['ms'],original_ms=ref['ms']))
    assert len(repeated)==18
    (root/'repeat.json').write_bytes(encoded(repeated))
    print('identical',sum(x['identical'] for x in repeated),len(repeated))
    report(root)
    hashes={p.name:digest(p.read_bytes()) for p in root.glob('T2D_*.csv')}
    report(root)
    assert all(digest((root/n).read_bytes())==h for n,h in hashes.items())
    print(len(hashes),'CSV files identical')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
