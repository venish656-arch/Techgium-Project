"""Compare two distinct external runs and package verified presentation evidence."""
import json
import sys
import zipfile
from pathlib import Path
from .evaluate import T4, ROOT, inventory, save, sha


def read(file):
    return json.loads(file.read_bytes())


def normalized(path):
    measured = read(path/"data/measured_results.json")
    for data in measured.values():
        for row in data["results"]:
            duration = row.pop("duration_ms")
            if type(duration) is not int or duration<0:
                raise ValueError("Invalid duration")
    return measured


def verify(a,b):
    a,b=a.resolve(),b.resolve()
    assert a!=b and a.parent==b.parent==ROOT.resolve()
    first,last=[read(p/"manifests/integration_manifest.json") for p in (a,b)]
    assert first["source_hashes"]==last["source_hashes"]
    for name,h in last["source_hashes"].items():
        assert sha(T4/name)==h,name
    assert first["definitions"]==last["definitions"]
    assert first["deterministic"]==last["deterministic"]
    for p,m in ((a,first),(b,last)):
        assert all(sha(p/k)==h for k,h in m["files"].items())
        assert all(sha(p/"data"/k)==h for k,h in m["deterministic"].items())
        assert all(sha(p/"data"/k)==h for k,h in m["definitions"].items())
    assert normalized(a)==normalized(b)
    assert last["browser"]["errors"]==[] and last["browser"]["views"]==5
    assert len(list((b/"screenshots").glob("*.png")))==8
    assert len(list((b/"reports").glob("*.pdf")))==2
    assert not last["results"]["failures"]
    assert all(last["results"]["negative"].values())
    assert all(last["results"]["metrics"][k][2]==1 for k in ("relations","serialization","containment","repeat"))
    proof=b/"manifests/reproduction.json"
    assert not proof.exists()
    save(proof,dict(runs=[a.name,b.name],equal=last["deterministic"],source_equal=True,
                    definitions=last["definitions"],results_equal_except="duration_ms",
                    exclusions=last["exclusions"]))
    inventory(b)
    z=ROOT.parent/"ThreatForge_M8_Integration_Deliverables.zip"
    if z.exists():
        z=z.with_name(z.stem+"_"+b.name+".zip")
    files=sorted(p for p in b.rglob("*") if p.is_file())
    for p in files:
        assert p.resolve().is_relative_to(b) and p.suffix in (".md",".csv",".json",".html",".png",".pdf")
        assert not any(word in p.read_bytes().lower() for word in
                       (b"ghp_",b"c:\\users",b"access_token",b"-----begin private key")),p
    with zipfile.ZipFile(z,"x",zipfile.ZIP_DEFLATED) as f:
        for p in files:
            f.write(p,p.relative_to(b).as_posix())
    with zipfile.ZipFile(z) as f:
        assert f.testzip() is None and len(set(f.namelist()))==len(files)
        assert all(".." not in n and ":" not in n and not n.startswith("/") for n in f.namelist())
        assert all(f.read(p.relative_to(b).as_posix())==p.read_bytes() for p in files)
        assert "ThreatForge_Integration_Observatory.html" in f.namelist()
    print(len(last["deterministic"]),"deterministic files matched")
    print(z,len(files),z.stat().st_size,sha(z))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Verification requires enabled assertions")
    verify(*map(Path,sys.argv[1:]))
