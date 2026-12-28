"""Package only reviewed research artifacts. No source staging or upload."""
import sys,subprocess,shutil,zipfile
from .protocol import Path,ROOT,sha,save,read
from .selection import guard
from .run import PIN
from .dashboard import NAME

HERE=Path(__file__).resolve().parent
INDEX='manifests/experiment_manifest.json'
PARENT='968c493f7e42162075de00c62eb3dc9b789ac88d'

def git(*args):
    return subprocess.check_output(['git',*args],text=True).strip()

def require(ok,hint):
    if not ok:raise ValueError(hint)

def inventory(d):
    found={}
    for f in d.rglob('*'):
        if not f.is_file():continue
        name=f.relative_to(d).as_posix()
        require(f.resolve().is_relative_to(d) and ':' not in name and '..' not in name and
                f.suffix in ('.md','.html','.pdf','.png','.json','.csv'),name)
        require(f.stat().st_size>0,name)
        if f.suffix not in ('.png','.pdf'):
            b=f.read_bytes().lower()
            require(not any(s in b for s in [b'c:/users',b'c:\\users',b'ghp_',b'-----begin private key',b'access_token']),name)
        if name!=INDEX:found[name]=sha(f)
    return found

def verify(d,check):
    d=d.resolve()
    require(d.parent==ROOT and d.name.startswith('run-'),'run path')
    guard(d/'data')
    require(sha(d/'data/candidate_freeze.json')==PIN,'choice')
    proof=read(d/'manifests/reproduction.json')
    for folder,hashes in [('data',proof['freeze']),('first',proof['equal']),('repeat',proof['equal'])]:
        require({p.name:sha(p) for p in (d/folder).iterdir()}==hashes,folder)
    qa=read(d/'manifests/browser_qa.json')
    require(not qa['errors'] and qa['views']==8 and qa['scenes']==12,'QA')
    require(len(list((d/'screenshots').glob('*.png')))==9,'screenshots')
    for n in [NAME,'research_summary.json','recommendation.json','session_stability.csv',
              'reports/ThreatForge_M9A_Research_Report.pdf','reports/ThreatForge_M9A_Overview.pdf',
              'reports/ThreatForge_M9A_Research_Report.md','manifests/independent_counts.json']:
        require((d/n).is_file(),n)
    if check:
        manifest=read(d/INDEX)
        require(manifest['files']==inventory(d),'artifact integrity')
        for f,v in manifest['sources'].items():require(sha(Path(f))==v,f)
        print('Hashes verified',len(manifest['files']))
        return
    require(git('rev-parse','HEAD')==PARENT and git('branch','--show-current')=='t3-t4','revision')
    require(not git('diff','--stat') and not git('diff','--cached','--stat'),'tracked change')
    names=git('ls-files','--others','--exclude-standard').splitlines()
    require(names and all(n.startswith(('t3/research/m9a/','t4/integration_research/m9a/','t3/test_m9a_','t4/test_m9a_')) for n in names),'scope')
    for file,target in [('README','README.md'),('Demo_Script','reports/ThreatForge_M9A_Demo_Script.md'),
                        ('Judge_QA','reports/ThreatForge_M9A_Judge_QA.md')]:
        shutil.copyfile(HERE/(file+'.md'),d/target)
    sources={f:sha(Path(f)) for f in names+git('ls-files','shared','t3','t4','CONTRACT.md','check.py','requirements.txt').splitlines()}
    save(d/INDEX,dict(revision=PARENT,branch='t3-t4',uncommitted=names,status=git('status','--porcelain','-uall'),
        sources=sources,protocol=read(d/'data/protocol.json'),candidate=read(d/'data/candidate_freeze.json'),
        environment=read(d/'perf/environment.json'),qa=qa,files=inventory(d)))
    verify(d,True)
    z=ROOT.parent/'ThreatForge_M9A_Research_Deliverables.zip'
    if z.exists():z=z.with_name(z.stem+'_'+d.name+'.zip')
    names=sorted([*read(d/INDEX)['files'],INDEX])
    with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED) as f:
        for n in names:f.write(d/n,n)
    with zipfile.ZipFile(z) as f:
        require(f.testzip()==None and f.namelist()==names,'ZIP')
        for n in names:
            require(f.getinfo(n).file_size==(d/n).stat().st_size and f.read(n)==(d/n).read_bytes(),n)
    print(z,len(names),z.stat().st_size,sha(z))

if __name__=='__main__':verify(Path(sys.argv[1]),'--check' in sys.argv)
