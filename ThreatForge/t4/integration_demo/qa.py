"""Exercise the exported file with offline Edge in the existing QA environment."""
import csv
import hashlib
import io
import json
import shutil
import sys
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

NAMES = ["Pipeline_Explorer","Pipeline_Replay","Contract_Inspector","Traceability_Journey",
         "Robustness_Lab","Metamorphic_Comparison","Performance_Observatory","Presentation_Mode"]


def pdf(browser,out):
    dest=out/"reports"
    data=json.loads((dest/"print.json").read_bytes())
    style="""<meta charset=utf-8><style>
    @page{size:A4;margin:0}body{margin:0;font:16px/1.46 'Segoe UI';color:#183751}
    section{padding:14mm 16mm;break-after:page}section:last-child{break-after:auto}
    header{border-top:6px solid #10877f;color:#086b68;font-weight:bold;padding-top:14px}
    h1{font-size:29px;margin:16px 0 20px}h2{font-size:19px;color:#00665d;margin:17px 0 4px}
    table{width:100%;border-collapse:collapse;margin-top:12px;font-size:15px}
    td{border:1px solid #d5e1ea;text-align:center;padding:5px}
    tr:first-child{background:#12354e;color:white}footer{font-size:13px;margin-top:18px;color:#42647d}
    </style>"""
    def page(title,items):
        text="<section><header>THREATFORGE   /   TECHgium PID 07300   •   M8</header><h1>"+escape(title)+"</h1>"
        peak=max(row[4] for row in data["table"][1:])
        for name,body in items:
            text+="<h2>"+escape(name)+"</h2>"+escape(body)
            if name.startswith("Pipeline"):
                text+="<table>"
                for i,row in enumerate(data["table"]):
                    text+="<tr>"
                    for j,v in enumerate(row):
                        fmt=f' style="background:linear-gradient(90deg,#bce8e4 {100*v/peak}%,transparent 0)"' if i and j==4 else ""
                        text+="<td"+fmt+">"+escape(str(v))+"</td>"
                    text+="</tr>"
                text+="</table>"
        return text+"<footer>Public T3 and T4 • Offline synthetic model • No field assurance</footer></section>"
    p=browser.new_page(offline=True)
    for name,pages in [("Overview",[("Integration at a glance",data["overview"])]),
                       ("Integration_Report",data["pages"])]:
        p.set_content(style+"".join(page(*args) for args in pages))
        heights=p.eval_on_selector_all("section","els=>els.map(e=>e.offsetHeight)")
        print(name,heights,flush=True)
        assert max(heights)<1122
        p.pdf(path=dest/f"ThreatForge_M8_{name}.pdf",prefer_css_page_size=True,print_background=True)
    p.close()


def verify(out):
    assert out.parent.name=="M8" and out.name.startswith("run-")
    meta=out/"manifests/integration_manifest.json"
    m=json.loads(meta.read_bytes())
    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    assert all(sha(out/k)==v for k,v in m["files"].items())
    def read(n):
        return json.loads((out/"data"/(n+".json")).read_bytes())
    runs=read("public_pipeline_results")
    results=read("measured_results")
    errors=[]
    sizes=[(1366,768),(1440,900),(1920,1080)]
    with TemporaryDirectory() as tmp, sync_playwright() as w:
        doc=Path(tmp)/"portable.html"
        shutil.copyfile(out/"ThreatForge_Integration_Observatory.html",doc)
        browser=w.chromium.launch(channel="msedge",headless=True)
        p=browser.new_page(offline=True)
        p.set_default_timeout(6000)
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.on("console",lambda msg:errors.append(msg.text) if msg.type=="error" else None)
        p.on("request",lambda r:errors.append(r.url) if not r.url.startswith(("file:","blob:","data:")) else None)
        p.goto(doc.as_uri())
        click,get,select=p.click,p.evaluate,p.select_option
        def nav(i):
            click("#tab"+str(i))
        def capture(i):
            p.screenshot(path=out/"screenshots"/f"{i:02}_{NAMES[i-1]}.png",full_page=True)
        def download(selector):
            with p.expect_download() as event:
                click(selector)
            return event.value.path().read_text(encoding="utf8")
        assert get("location.protocol==='file:'")
        for width,height in sizes:
            p.set_viewport_size(dict(width=width,height=height))
            for i in range(5):
                nav(i)
                assert get("document.documentElement.scrollWidth<=innerWidth"),(width,i)
                assert get("""[...document.querySelectorAll('button,td,th')].filter(e=>e.offsetWidth)
                .every(e=>e.scrollWidth<=e.clientWidth+2)"""),(width,i)
                assert get("""[...document.querySelectorAll('main svg text')].every(e=>{
                const b=e.getBBox();return b.x>=0&&b.x+b.width<=e.ownerSVGElement.viewBox.baseVal.width})"""),(width,i)
            print(width,height,"five views",flush=True)
        click("#reset")
        defs=read("integration_scenarios")
        for sid,run in runs.items():
            select("#scenario",sid)
            a,src=defs[sid]["architecture"],defs[sid]["sources"]
            plan=run["plan"]
            expected=[a["interfaces"],[s["text"] for s in src],plan["functions"],plan["mappings"],
                      plan["threats"],plan["cases"],results[sid]["results"],results[sid]["results"]]
            rendered=get("""()=>Array.from({length:8},(_,j)=>{
            document.getElementById('stage'+j).click();
            return JSON.parse(document.querySelectorAll('main pre')[1].textContent)})""")
            assert rendered==expected,sid
            nav(1)
            assert json.loads(p.text_content("#jsonText"))==plan
            for j,case in enumerate(plan["cases"]):
                p.locator("#left button").nth(j).click()
                assert p.inner_text("#right tr.selected button")==case["id"]
            nav(0)
        print(len(runs),"scenarios × eight rendered stages",flush=True)
        click("#reset")
        click("#play")
        p.locator("#stage1.active").wait_for()
        click("#pause")
        assert get("timer===null")
        click("#next")
        click("#prev")
        assert get("stage===1")
        click("#restart")
        click("#complete")
        assert p.locator("main tbody tr").count()==8
        nav(1)
        for key,expected in dict(Architecture=defs["S00"]["architecture"],Source=defs["S00"]["sources"],
                                 Plan=runs["S00"]["plan"],Results=results["S00"]).items():
            select("#object",key)
            assert json.loads(download("#json"))==expected
        p.locator("#right button").last.click()
        assert p.inner_text("#left .selected button")==runs["S00"]["plan"]["cases"][-1]["id"]
        nav(2)
        select("#verdict","Review only")
        assert p.locator("#chain tbody tr").count()==2 and "UNTESTED" in p.inner_text("#chain")
        select("#scenario","S13")
        assert "Unavailable" in p.inner_text("#chain") and "No source association" in p.inner_text("main")
        select("#scenario","S11")
        assert "review" in p.inner_text("main")
        select("#scenario","S00")
        select("#case","0")
        link=read("traceability")["S00"][0]
        assert p.eval_on_selector_all("#chain .selected td","els=>els.map(x=>x.textContent)") == [
            link["interface"],link["function"],link["threat"],link["id"],link["expected"],
            link["result"]["actual"],link["result"]["status"]]
        nav(3)
        assert p.eval_on_selector_all("#heat button","els=>els.map(x=>x.title.split(' ').pop())")==[r["state"] for r in read("transformations")]
        p.locator("#heat button").nth(12).click()
        assert json.loads(p.text_content("main pre"))==read("transformations")[12]
        assert "K1 ERROR" in p.inner_text("main") and "exception" in p.inner_text("#errors")
        nav(4)
        timing=read("timing")
        for n in sorted({x["interfaces"] for x in timing["stats"]}):
            select("#size",str(n))
            cells=p.eval_on_selector_all("#bench tbody tr","rows=>rows.map(r=>[...r.cells].map(c=>c.textContent))")
            for row,x in zip(cells,[x for x in timing["stats"] if x["interfaces"]==n],strict=True):
                assert row[0]==x["stage"] and abs(float(row[3])-x["median"])<.000051 and abs(float(row[4])-x["p95"])<.000051
        assert [int(x["ns"]) for x in csv.DictReader(io.StringIO(download("#csv")))]==[x["ns"] for x in timing["samples"]]
        click("#present")
        get("document.documentElement.requestFullscreen=undefined")
        click("#full")
        for j in range(10):
            assert get("scene")==j
            if j<9:p.keyboard.press("ArrowRight")
        p.keyboard.press("ArrowLeft")
        assert get("scene")==8
        p.keyboard.press("Escape")
        assert get("scene===-1 && view===0 && stage===0")
        assert not errors,errors
        capture(1)
        click("#stage6")
        capture(2)
        nav(1)
        capture(3)
        nav(2)
        capture(4)
        nav(3)
        select("#relation","13")
        capture(5)
        select("#relation","2")
        capture(6)
        nav(4)
        select("#size","50")
        capture(7)
        click("#present")
        for _ in range(5):click("#advance")
        capture(8)
        pdf(browser,out)
        browser.close()
        assert not errors,errors
    report=dict(engine="offline Edge",sizes=sizes,views=5,scenes=10,stages=8,scenarios=len(runs),
                heatmap=len(read("transformations")),errors=errors)
    print(report)
    (out/"manifests/browser_qa.json").write_text(json.dumps(report,indent=2))
    m["browser"]=report
    m["files"]={p.relative_to(out).as_posix():sha(p) for p in out.rglob("*") if p.is_file() and p!=meta}
    meta.write_text(json.dumps(m,indent=2),encoding="utf8")


if __name__=="__main__":
    verify(Path(sys.argv[1]).resolve())
