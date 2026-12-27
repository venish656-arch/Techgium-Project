"""Optional offline Edge checks and presentation exports in the isolated QA environment."""
import csv
import io
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright


def summary(p, root):
    """Print measured lab results in one landscape page."""
    p.evaluate("""()=>{
      document.querySelector('header').remove();
      document.querySelector('nav').remove();
      document.querySelector('.tools').remove();
      document.querySelector('.tabs').remove();
      document.querySelector('#coverage h1').textContent='ThreatForge   /   PID 07300    •    Defensive Policy Lab';
      const i=D.isolation;
      const box=document.createElement('div');box.className='notice soft';
      box.textContent='Isolation   •   '+i.corresponding+' corresponding changes over '+i.undirected+
        ' unique transitions. '+i.unrelated+' unrelated changes. '+i.missing+' missing changes.';
      document.querySelector('#repeat').after(box);
      const scope=document.createElement('p');
      scope.textContent='Local lock and approval flags are fictional. No physical or cryptographic verification. Verdicts pending M7.';
      document.querySelector('#coverage').append(scope);
    }""")
    p.add_style_tag(content="""
      @page{size:A4 landscape;margin:12mm}
      body{font:15px/1.45 'Segoe UI';background:white}
      main{padding:0}h1{color:#0f766e;font-size:26px}
      #metrics{grid-template-columns:repeat(6,1fr)}.stat{padding:9px}
      th,td{padding:9px}#balance{overflow:visible}
      th{background:#102a43;color:white}article{padding:12px}
      """)
    p.pdf(path=root/"reports/ThreatForge_M6_Policy_Summary.pdf",prefer_css_page_size=True,
          print_background=True)


def verify(root: Path):
    """Check a portable copy against the separate Python export, then capture the original."""
    doc = root/"ThreatForge_Defensive_Policy_Lab.html"
    states = json.loads((root/"data/policy_observations.json").read_bytes())
    errors = []
    with TemporaryDirectory() as folder, sync_playwright() as w:
        browser = w.chromium.launch(channel="msedge",headless=True)
        p = browser.new_page(offline=True)
        p.set_default_timeout(5500)
        p.on("pageerror", lambda e:errors.append(str(e)))
        p.on("console", lambda m:errors.append(m.text) if m.type=="error" else None)
        p.on("request", lambda r:errors.append(r.url) if not r.url.startswith(("file:","blob:","data:")) else None)
        copy = Path(folder)/"standalone.html"
        shutil.copyfile(doc,copy)
        p.goto(copy.as_uri())
        click, get, press = p.click,p.evaluate,p.keyboard.press
        def nav(j):
            click(f"nav button:nth-child({j})")
        def capture(name):
            p.screenshot(path=root/"screenshots"/(name+".png"),full_page=True)
        def download(button):
            with p.expect_download() as handle:
                click(button)
            return handle.value.path().read_text(encoding="utf8")
        assert get("location.protocol==='file:' && D.states")==states
        for width,height in [(1280,720),(1366,768),(1920,1080)]:
            p.set_viewport_size(dict(width=width,height=height))
            for j in range(1,5):
                nav(j)
                assert get("document.documentElement.scrollWidth<=innerWidth")
                assert get("""[...document.querySelectorAll('button,select,td,th,code,.badge')]
                    .filter(e=>e.offsetWidth).every(e=>e.scrollWidth<=e.clientWidth+1)"""),(width,j)
                if j==2:
                    assert get("""[...$('diagram').querySelectorAll('text')].every(t=>{
                         const r=t.getBBox();return r.x>=0&&r.x+r.width<=720})""")
            print(width,height,"four views verified",flush=True)
        click("#reset")
        for item in states.values():
            if item["name"]:
                p.select_option("#scenario",item["id"])
                assert p.inner_text("#state")==item["id"]
        click("#reset")
        # Gray-code order visits every state via a single switch transition.
        for n in range(64):
            key="S"+format(63^(n^(n>>1)),"06b")
            if n:
                j=next(j for j,(a,b) in enumerate(zip(previous[1:],key[1:])) if a!=b)
                click("#toggle"+str(j))
            previous=key
            rows=states[key]["observations"]
            rendered=get("""[...document.querySelectorAll('#cards article')].map(c=>[
               c.querySelector('code').textContent,c.querySelector('.switch').getAttribute('aria-checked'),
               c.querySelector('.badge').textContent,c.querySelector('p').textContent,
               c.querySelector('small').textContent])""")
            assert p.inner_text("#state")==key and rendered==[
                [r["condition"],str(r["state"]).lower(),r["outcome"],r["reason"],r["origin"]] for r in rows]
            assert get("[...document.querySelectorAll('#stats b')].map(e=>e.textContent).slice(1,4)")==[
                str(states[key]["accepted"]),str(states[key]["rejected"]),states[key]["lock"]]
        print("All 64 profiles and 384 rendered decisions, reasons and origins matched",flush=True)
        assert json.loads(download("#export"))==states[previous]
        click("#ordinary")
        p.focus("#toggle0")
        press("Space")
        assert p.inner_text("#state")=="S011111"
        p.locator(".details").first.click()
        for j,row in enumerate(states["S011111"]["observations"]):
            p.select_option("#policy",index=j)
            for _ in range(2):
                obs=states[p.inner_text("#state")]["observations"][j]
                assert p.inner_text("#truth .selected .badge")==obs["outcome"]
                assert p.inner_text("#why p")==obs["explanation"]
                assert p.locator("#truth tbody tr").count()==2
                click("#flip button")
        nav(3)
        assert p.inner_text("#difference .stat:first-child b")=="1"
        p.select_option("#right","S010101")
        assert p.locator("#pairs tr.selected").count()==3
        click("#swap")
        assert p.input_value("#left")=="S010101"
        nav(4)
        assert p.locator("#balance tbody tr").count()==6
        click("#isolation")
        matrix=get("[...document.querySelectorAll('#matrix tbody tr')].map(r=>[...r.cells].slice(1).map(x=>+x.textContent))")
        assert matrix==[[64*int(j==k) for j in range(6)] for k in range(6)]
        click("#browse")
        assert p.locator("#records tbody tr").count()==64
        p.select_option("#filter","DEBUG_LOCK")
        p.select_option("#outcome","LOCKED")
        assert p.locator("#records tbody tr").count()==32
        p.fill("#query","S111111")
        exported=list(csv.DictReader(io.StringIO(download("#filtered"))))
        assert len(exported)==6 and {r["scenario"] for r in exported}=={"S111111"}
        p.locator("#records button").first.click()
        assert p.is_visible("#overview") and p.inner_text("#state")=="S111111"
        assert get("D.states")==states
        click("#present")
        for j in range(10):
            assert get("scene")==j
            if j<9:
                press("ArrowRight")
        press("ArrowLeft")
        assert get("scene")==8
        click("#restart")
        assert get("scene")==0
        press("Escape")
        assert get("scene===-1 && key==='S111111'")
        assert not errors,errors
        p.goto(doc.as_uri())
        capture("01_Policy_Overview")
        click("#toggle0")
        p.locator(".details").first.click()
        capture("02_Decision_Inspector")
        nav(3)
        p.select_option("#right","S010101")
        capture("03_Scenario_Comparison")
        nav(4)
        capture("04_Policy_Coverage")
        click("#isolation")
        capture("05_Isolation_Matrix")
        click("#present")
        click("#next")
        click("#next")
        capture("06_Presentation_Mode")
        click("#present")
        nav(4)
        summary(p,root)
        assert not errors,errors
        browser.close()
    path=root/"manifests/policy_manifest.json"
    m=json.loads(path.read_bytes())
    m["files"]=sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    m["browser_qa"]="Offline Edge, 64 states, 384 observations, 10 scenes, 3 viewport sizes"
    path.write_text(json.dumps(m,indent=2),encoding="utf8")
    print("Offline copy, inspector, swap, filters, exports, keyboard and tour verified. No network or console errors.")


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve())
