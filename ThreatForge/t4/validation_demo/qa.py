"""Run with the external Playwright environment. No project imports required."""
import csv
import hashlib
import io
import json
import shutil
import sys
from collections import defaultdict, Counter
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

NAMES = ["Validation_Overview","Decision_Inspector","Traceability_Explorer",
         "Experiment_Lab","Correction_Revalidation","Research_Evidence",
         "Confusion_Matrix","Isolation_Matrix","Presentation_Mode"]


def print_reports(browser, out):
    d = out/"reports"
    data = json.loads((d/"print.json").read_bytes())
    head = """<meta charset=utf-8><style>
    @page{size:A4;margin:0}body{margin:0;color:#183450;font:16px/1.45 'Segoe UI'}
    section{padding:15mm 16mm;break-after:page}section:last-child{break-after:auto}
    header{color:#006866;border-top:6px solid #007673;padding-top:12px;font-weight:bold}
    h1{font-size:29px;margin:14px 0 20px}h2{font-size:19px;color:#056765;margin:17px 0 3px}
    table{width:100%;text-align:center;border-collapse:collapse;margin-top:10px}
    td{padding:5px;border:1px solid #d7e5ef}tr:first-child{background:#183450;color:white}
    .hi{background:#def6f1;font-weight:bold}footer{margin-top:20px;font-size:13px;color:#436079}
    </style>"""
    def page(title, items):
        body = "<section><header>THREATFORGE   /   TECHgium PID 07300   •   M7</header><h1>"+escape(title)+"</h1>"
        for k, text in items:
            body += "<h2>"+escape(k)+"</h2>"+escape(text)
            if k in data["tables"]:
                body += "<table>"
                for i,row in enumerate(data["tables"][k]):
                    body += "<tr>"+ "".join('<td class="'+("hi" if i==j and i and k!="Elapsed milliseconds" else "")+'">'+escape(str(v))+"</td>" for j,v in enumerate(row))+"</tr>"
                body += "</table>"
        return body+"<footer>Explainable Requirements Validation  /  Synthetic evidence only  /  No field assurance</footer></section>"
    pages = data["pages"]
    overview = [pages[0][1][0],pages[0][1][3],pages[1][1][2],pages[2][1][1],pages[3][1][2]]
    p = browser.new_page(offline=True)
    for name, group in [("Overview",[("Validation at a glance",overview)]),("Validation_Report",pages)]:
        p.set_content(head+"".join(page(*args) for args in group))
        heights = p.eval_on_selector_all("section","els=>els.map(e=>e.offsetHeight)")
        print(name, heights, flush=True)
        assert max(heights)<1122
        p.pdf(path=d/f"ThreatForge_M7_{name}.pdf",prefer_css_page_size=True,print_background=True)
    p.close()


def verify(out):
    assert out.parent.name=="M7" and out.name.startswith("run-")
    meta = out/"manifests/validation_manifest.json"
    manifest = json.loads(meta.read_bytes())
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    assert all(digest(out/n)==h for n,h in manifest["files"].items())
    records = defaultdict(list)
    with (out/"data/verdict_classifications.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            records[r["profile"][1:]].append(r)
    assert len(records)==729
    errors = []
    sizes = [(1366,768),(1440,900),(1920,1080)]
    with TemporaryDirectory() as tmp, sync_playwright() as w:
        doc = Path(tmp)/"demo.html"
        shutil.copyfile(out/"ThreatForge_Validation_Lab.html",doc)
        browser = w.chromium.launch(channel="msedge",headless=True)
        p = browser.new_page(offline=True)
        p.set_default_timeout(8000)
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: errors.append(m.text) if m.type=="error" else None)
        p.on("request", lambda r: errors.append(r.url) if not r.url.startswith(("file:","blob:","data:")) else None)
        p.goto(doc.as_uri())
        click, get, select = p.click, p.evaluate, p.select_option
        def nav(i):
            click("#tab"+str(i))
        def snap(i, selector=None):
            target = out/"screenshots"/f"{i:02}_{NAMES[i-1]}.png"
            if selector:
                p.locator(selector).screenshot(path=target)
            else:
                p.screenshot(path=target,full_page=True)
        def download(selector):
            with p.expect_download() as event:
                click(selector)
            return event.value.path().read_text(encoding="utf8")

        assert get("location.protocol==='file:'")
        for width,height in sizes:
            p.set_viewport_size(dict(width=width,height=height))
            for v in range(6):
                nav(v)
                assert get("document.documentElement.scrollWidth<=innerWidth"), (width,v)
                clipped = get("""[...document.querySelectorAll('button,td,th,input')].filter(e=>e.offsetWidth&&e.scrollWidth>e.clientWidth+2).map(e=>e.textContent)""")
                assert not clipped,(width,v,clipped)
                assert get("""[...document.querySelectorAll('main svg text')].every(e=>{
                  const b=e.getBBox();return b.x>=0&&b.x+b.width<=e.ownerSVGElement.viewBox.baseVal.width})""")
            print(width,height,"six views",flush=True)
        click("#reset")
        select("#profile","empty")
        assert "UNTESTED" in p.inner_text("main") and "N/A" in p.inner_text("main")
        select("#profile","120010")
        for label in ("PASS","FAIL","ERROR"):
            select("#filter0",label)
            assert p.locator("#cases tbody tr").count()==sum(r["status"]==label for r in records["120010"])
        select("#filter0","")
        select("#filter1","LENGTH")
        assert p.locator("#cases tbody tr").count()==1
        select("#filter1","")
        select("#filter2","I1")
        assert p.locator("#cases tbody tr").count()==sum(r["interface"]=="I1" for r in records["120010"])
        select("#filter2","")
        p.fill("#query","K2")
        assert [r["id"] for r in csv.DictReader(io.StringIO(download("#csv")))]==["K2"]
        click("#cases button")
        assert json.loads(download("#caseJson"))["status"]=="ERROR"
        select("#case","0")
        assert "FAIL" in p.inner_text("main")
        assert get("document.querySelector('main svg text:last-of-type')!==null")
        nav(2)
        select("#traceFilter","only")
        assert p.locator("g[role=button]").count()==2
        select("#traceFilter","")
        p.locator("g[role=button]").first.press("Enter")
        nav(3)
        for j in range(6):
            select("#digit"+str(j),"2")
        assert get("key")=="222222"
        assert all(r["status"]=="ERROR" for r in json.loads(download("#export"))["rows"])
        # Use the same state transition as the six selectors. Read rendered cells.
        rendered = get("""codes=>codes.map(k=>{
          choose(k,3);
          return [[...document.querySelectorAll('#cases tbody tr')].map(r=>[...r.cells].slice(0,5).map(c=>c.textContent)),
          [...document.querySelectorAll('[data-metric]')].map(n=>n.textContent)]
        })""",list(records))
        def rate(a,b):
            return f"{100*a/b:.1f}".removesuffix(".0")+f"% ({a}/{b})" if b else "N/A"
        for code,(rows,counts) in zip(records,rendered,strict=True):
            expected = records[code]
            assert rows==[[r[k] for k in ("id","kind","expected","actual","status")] for r in expected],code
            c=Counter(r["status"] for r in expected)
            ok=c["PASS"]+c["FAIL"]
            assert counts==["6",str(c["PASS"]),str(c["FAIL"]),str(c["ERROR"]),rate(ok,6),rate(c["PASS"],ok)],(code,counts)
        print(len(rendered),"profiles verified via DOM",flush=True)
        select("#profile","120010")
        click("#baseline")
        click("#restore")
        assert p.locator("#comparison .selected").count()==3
        select("#profile","restored")
        assert p.locator("#comparison .selected").count()==0
        nav(5)
        click("#confusion button:nth-child(1)")
        for name in ("confusion","isolation"):
            with (out/f"data/{name}_matrix.csv").open(encoding="utf-8-sig") as f:
                expected = list(csv.reader(f))[1:]
            assert p.eval_on_selector_all("#"+name+" tbody tr","rows=>rows.map(r=>[...r.cells].map(c=>c.textContent))")==expected
        click("#present")
        for j in range(10):
            assert get("scene")==j
            if j<9:
                p.keyboard.press("ArrowRight")
        p.keyboard.press("ArrowLeft")
        assert get("scene")==8
        p.keyboard.press("Escape")
        assert get("scene===-1 && key==='native'")
        assert not errors, errors
        snap(1)
        select("#profile","100000")
        nav(1)
        snap(2)
        nav(2)
        snap(3)
        select("#profile","120010")
        for v in (3,4,5):
            nav(v)
            snap(v+1)
        snap(7,"article:has(#confusion)")
        snap(8,"article:has(#isolation)")
        click("#present")
        for _ in range(4):
            click("#next")
        snap(9)
        assert not errors, errors
        print_reports(browser,out)
        browser.close()
    result = dict(engine="offline Edge",profiles=len(records),classifications=sum(map(len,records.values())),
                  sizes=sizes,errors=errors,scenes=10,views=6)
    (out/"manifests/browser_qa.json").write_text(json.dumps(result,indent=2))
    manifest["browser"]=result
    manifest["files"]={p.relative_to(out).as_posix():digest(p) for p in sorted(out.rglob("*")) if p.is_file() and p!=meta}
    meta.write_text(json.dumps(manifest,indent=2),encoding="utf8")
    print(result)


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve())
