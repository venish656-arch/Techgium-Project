"""Optional local Edge checks, run from a separate Playwright environment."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
errors = []
names = ["Overview","Traceability","Mapping_Inspector","Review_Queue","Research_Lab"]
with sync_playwright() as w:
    b = w.chromium.launch(channel="msedge",headless=True)
    p = b.new_page(offline=True,accept_downloads=True)
    p.set_default_timeout(4500)
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.on("console",lambda m:errors.append(m.text) if m.type=="error" else None)
    p.on("request",lambda r:errors.append(r.url) if not r.url.startswith(("file:","blob:","data:")) else None)
    p.goto((root/"ThreatForge_Interactive_Demo.html").as_uri())
    def click(k):
        p.locator(f'[data-action="{k}"]').first.click()
    def arch(label):
        p.select_option("#arch",index=p.evaluate("s=>names.findIndex(n=>n.includes(s))",label))
    def get(expr):
        return p.evaluate(expr)
    def download(k):
        with p.expect_download() as d:
            click(k)
        return d.value.path().read_text(encoding="utf8")
    print(p.url, get("[different?.key,sparse?.key]"))
    for width,height in [(1280,720),(1366,768),(1920,1080)]:
        p.set_viewport_size(dict(width=width,height=height))
        p.click("#reset")
        for j,name in enumerate(names):
            if j==3:
                arch("D4-Comfort")
            click("view:"+str(j))
            assert not errors,errors
            assert get("V")==j and get("document.documentElement.scrollWidth")<=width
            if j==1:
                assert get("""Array.from(document.querySelectorAll('#canvas g')).every((n,i,all)=>{
                  const r=n.querySelector('rect').getBoundingClientRect();
                  return all.slice(i+1).every(m=>{const q=m.querySelector('rect').getBoundingClientRect();
                  return r.right<=q.left||q.right<=r.left||r.bottom<=q.top||q.bottom<=r.top})
                })""")
            if width==1920:
                p.screenshot(path=root/f"0{j+1}_{name}.png",full_page=True)
        print(width,height,"5 views OK")
    p.click("#reset")
    click("view:1")
    for j in range(get("names.length")):
        p.select_option("#arch",index=j)
        assert get("A===D.examples[document.querySelector('#arch').selectedIndex]")
        assert get("""[...document.querySelectorAll('#canvas g')].every(g=>{
          const box=g.querySelector('rect').getBBox()
          return [...g.querySelectorAll('text')].every(t=>{
            const r=t.getBBox()
            return r.x+r.width <= box.width+1 && r.y+r.height <= box.height+1
          })
        })"""),get("A.key")
    arch("Fixture")
    p.locator('[data-key="case:K6"]').click()
    assert get("I.id")=="I2" and "Pending T4" in p.inner_text("#detail")
    click("focus")
    assert not p.locator('[data-key="case:K1"]').is_visible()
    click("collapse")
    assert not p.locator('[data-key="case:K6"]').is_visible()
    click("resetgraph")
    p.select_option("#category",label="review")
    assert p.locator("#canvas g:visible").count()==8
    click("resetgraph")
    p.fill("#find","speed")
    assert p.locator("#canvas g.dim").count()>0
    click("trace")
    click("skip")
    vb=p.get_attribute("#canvas","viewBox")
    click("in")
    assert vb!=p.get_attribute("#canvas","viewBox")
    p.locator("#canvas").scroll_into_view_if_needed()
    r=p.locator("#canvas").bounding_box()
    old=get("box")
    p.mouse.move(r["x"]+3,r["y"]+3)
    p.mouse.down()
    p.mouse.move(r["x"]+50,r["y"]+35)
    p.mouse.up()
    assert old!=get("box")
    click("out")
    click("fit")
    assert vb==p.get_attribute("#canvas","viewBox")
    assert "canvas" in download("svg")
    arch("D5-Lighting")
    click("view:2")
    p.select_option("#iface",index=get("A.rows.findIndex(i=>i.id==='U197')"))
    assert not get("reveal")
    click("reveal")
    assert "Incorrect" in p.inner_text("main")
    click("cand:"+get("I.candidates[1].id"))
    assert get("chosen.rank")==2
    p.locator("main > details > summary").click()
    click("greedy")
    assert get("greedy")
    click("view:3")
    click("accept")
    assert json.loads(download("annotations"))
    click("undo")
    assert not get("Object.keys(annotations).length")
    click("cand:"+get("I.candidates.find(f=>f.owner&&f.owner!==I.id).id"))
    click("alternative")
    assert "Conflict" in p.inner_text("main")
    click("reject")
    click("clear")
    assert not get("Object.keys(annotations).length")
    p.fill("#search","U197")
    p.select_option("#filter",label="Contested")
    click("view:4")
    for k in get("Object.keys(A.presets)"):
        p.select_option("#preset",label=k)
        assert get("preset")==k
    click("restore")
    assert get("preset")=="Production"
    for k in get("Object.keys(D.charts)"):
        p.select_option("#metric",label=k)
        assert p.locator(".chart g").count()>0
    assert "omitted_gap_pp" in download("csv")
    p.select_option("#dataset",label="Held-out")
    assert "Held-out" in download("methods")
    p.click("#present")
    for i in range(9):
        assert get("scene")==i
        if i<8:p.keyboard.press("ArrowRight")
    p.keyboard.press("ArrowLeft")
    assert get("scene")==7
    p.click("#present")
    p.click("#reset")
    assert get("scene===-1 && V===0 && A===fixture")
    assert not errors,errors
    print("Offline interactions, downloads, tour and keyboard OK. No external requests or console errors.")
    b.close()
