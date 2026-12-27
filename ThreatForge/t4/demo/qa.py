"""Optional offline Edge QA, screenshots and single-page PDF from exported data."""
import csv
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from shutil import copyfile
from playwright.sync_api import sync_playwright


def pdf(page,root):
    # Reuse the actual duration chart and measured cards from the monitor.
    page.evaluate("""()=>{
      document.querySelector('header').remove();
      document.querySelector('nav').remove();
      document.querySelector('.controls').remove();
      document.querySelector('footer').remove();
      document.querySelector('h1#pdf')?.remove();
      const h=document.createElement('h1');
      h.textContent='ThreatForge  /  PID 07300     •     Virtual ECU Monitor';
      document.querySelector('main').prepend(h);
      const t=document.createElement('p');
      t.textContent='Sensor → Gateway → Display    •    Fictional comfort readings on one shared in-process VirtualBus';
      h.after(t);
      const table=document.createElement('table');
      const line=values=>{const row=table.insertRow();for(const x of values)row.insertCell().textContent=x};
      line(['Workload','Sent','Gateway in','Forwarded','Display in','Completed','Timeouts','Errors','Total ms']);
      for(const run of Object.values(record.scenarios)){
        const s=run.summary;
        line([s.requested,s.sent,s.received_gateway,s.forwarded,s.received_display,s.completed,s.timeouts,s.errors,ms(s.elapsed_ns)]);
      }
      t.after(table);
      const r=record.reliability;
      document.querySelector('#limits').textContent+=' '+r.unique_channels+' distinct channels in the repeat study. Defensive validation is pending.';
    }""")
    page.add_style_tag(content="""
        @page {size:A4 landscape;margin:10mm}
        body{font:14px 'Segoe UI';background:white}main{padding:0}
        main>h1{color:#0f766e;font-size:25px}
        table{margin-bottom:16px}td{padding:6px}tr:first-child{background:#102a43;color:white}
        .stats{grid-template-columns:repeat(8,minmax(0,1fr));gap:5px}
        .stat{padding:5px}#durations{height:192px}article{padding:8px}
        #limits{margin:8px 0;padding:6px}
        """)
    page.pdf(path=root/"reports/ThreatForge_M5_Simulation_Summary.pdf",
             prefer_css_page_size=True,print_background=True)


def verify(page,root):
    issues=[]
    page.on("pageerror",lambda err:issues.append(str(err)))
    page.on("console",lambda msg:issues.append(msg.text) if msg.type=="error" else None)
    page.on("request",lambda r:issues.append(r.url) if not r.url.startswith(("file:","blob:","data:")) else None)
    click=page.click
    get=page.evaluate
    press=page.keyboard.press
    page.set_default_timeout(5000)
    def download(key):
        with page.expect_download() as info:
            click("#"+key)
        return info.value.path().read_text(encoding="utf8")
    def capture(name):
        page.screenshot(path=root/"screenshots"/(name+".png"),full_page=True,animations="disabled")
    def layout():
        assert get("document.documentElement.scrollWidth<=innerWidth")
        assert get("""[...document.querySelectorAll('#nodes g')].every(g=>
          [...g.querySelectorAll('text')].every(t=>t.getBBox().x+t.getBBox().width<290))""")
    page.goto((root/"ThreatForge_Virtual_ECU_Monitor.html").as_uri())
    assert get("location.protocol==='file:' && run.summary.requested===5")
    original=get("run")
    for width,height in [(1280,720),(1366,768),(1920,1080)]:
        page.set_viewport_size({"width":width,"height":height})
        click("#reset")
        layout()
        if width==1920:
            capture("01_Simulation_Overview")
        click("#next")
        assert get("index===1 && $('DisplayValue').textContent.startsWith('—')")
        if width==1920:
            capture("02_Sensor_Transmission")
        click("#next")
        assert get("index===2 && $('GatewayValue').textContent.includes(String(run.inputs[0]))")
        if width==1920:
            capture("03_Gateway_Reception")
        for _ in range(3):
            click("#next")
        assert get("index===5 && $('DisplayValue').textContent===run.inputs[0]+' pts'")
        click("#prev")
        assert get("index===4 && $('DisplayValue').textContent==='— pts'")
        click("#end")
        layout()
        if width==1920:
            capture("04_Display_Observation")
        click("nav button:nth-child(2)")
        assert page.locator("tbody tr").count()==len(original["events"])
        assert get("document.documentElement.scrollWidth<=innerWidth")
        if width==1920:
            capture("05_Event_Timeline")
        click("nav button:nth-child(3)")
        assert get("document.documentElement.scrollWidth<=innerWidth")
        if width==1920:
            capture("06_Reliability_Results")
        print(width,height,"all views checked",flush=True)
    click("#reset")
    page.select_option("#speed","4")
    click("#play")
    page.locator("#SensorLast",has_text="SENSOR SENT").wait_for()
    click("#play")
    assert get("timer===null")
    click("#restart")
    assert get("index===0")
    click("#play")
    page.select_option("#scenario","20")
    assert get("timer===null && index===0 && run.inputs.length===20")
    for size in ("1","50","5"):
        page.select_option("#scenario",size)
        click("#end")
        assert get("index===run.events.length-1 && run.summary.completed===run.inputs.length")
    click("#Gateway")
    assert get("selected==='Gateway'")
    click("#all")
    page.select_option("#jump","3")
    assert get("index===11")
    click("#end")
    click("nav button:nth-child(2)")
    page.select_option("#component","Display")
    page.select_option("#seq","3")
    page.select_option("#category","DISPLAY_UPDATED")
    assert page.locator("tbody tr").count()==1
    click("tbody tr")
    assert get("index===15")
    click("#clear")
    assert page.locator("tbody tr").count()==16
    assert json.loads(download("json"))==original["events"]
    rows=list(csv.DictReader(io.StringIO(download("csv"))))
    assert len(rows)==len(original["events"])
    assert all(row=={k:"" if v is None else str(v) for k,v in e.items()}
               for row,e in zip(rows,original["events"]))
    assert json.loads(download("summary"))==dict(run_id=original["run_id"],**original["summary"])
    click("#tour")
    for j in range(9):
        assert get("scene")==j
        if j<8:
            press("ArrowRight")
    press("ArrowLeft")
    assert get("scene===7")
    click("#again")
    assert get("scene===0 && index===0")
    press("Escape")
    assert get("scene===-1")
    click("nav button:nth-child(3)")
    pdf(page,root)
    assert not issues,issues
    print("Offline controls, filters, exports, keyboard and tour verified. No external requests or console errors.")


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    with TemporaryDirectory() as temp, sync_playwright() as w:
        browser=w.chromium.launch(channel="msedge",headless=True)
        target=Path(temp)/"standalone.html"
        copyfile(root/"ThreatForge_Virtual_ECU_Monitor.html",target)
        page=browser.new_page(offline=True)
        page.goto(target.as_uri())
        assert page.evaluate("run.events.length===27 && document.querySelectorAll('#nodes g').length===3")
        verify(page,root)
        browser.close()
