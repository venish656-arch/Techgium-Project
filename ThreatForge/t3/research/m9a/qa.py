"""Run as a standalone file with the external Playwright environment."""
from pathlib import Path
import csv, json, shutil, sys, tempfile
from playwright.sync_api import sync_playwright

def qa(d):
    report=json.loads((d/'research_summary.json').read_bytes())
    screenshots=d/'screenshots'
    screenshots.mkdir(exist_ok=True)
    errors=[]
    sizes=[(1366,768),(1440,900),(1920,1080)]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as w:
        file=Path(tmp)/'offline.html'
        shutil.copyfile(d/'ThreatForge_Research_Observatory.html',file)
        browser=w.chromium.launch(channel='msedge',headless=True)
        p=browser.new_page(offline=True)
        p.set_default_timeout(4000)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        p.on('request',lambda q:errors.append(q.url) if not q.url.startswith(('file:','blob:')) else None)
        p.goto(file.as_uri())
        assert not errors,errors
        click=lambda t:p.get_by_role('button',name=t,exact=True).first.click()
        view=lambda j:p.locator('nav button').nth(j).click()
        sel=lambda k,v:p.select_option('#'+k,str(v))
        text=lambda:p.inner_text('#grid')
        def snap(name):
            p.screenshot(path=screenshots/(name+'.png'),full_page=True)
        for width,height in sizes:
            p.set_viewport_size(dict(width=width,height=height))
            for j in range(8):
                view(j)
                assert p.locator('section').count()>=2
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
                assert p.eval_on_selector_all('svg text','els=>els.every(e=>e.getBBox().x>=-1 && e.getBBox().x+e.getBBox().width<=e.ownerSVGElement.viewBox.baseVal.width+1)')
                assert not errors,errors
                if width==1440:snap('0'+str(j+1)+'_'+p.inner_text('#title').replace(' ','_').replace('&','and'))
            print(width,'eight views',flush=True)
        click('Reset')
        for split in ['development','holdout']:
            sel('split',split)
            for m in report[split]:
                sel('m',m['method'])
                assert p.locator('.tiles strong').nth(1).inner_text()==f"{m['correct']/m['N']:.2%}"
        sel('domain','D06');sel('m','A5')
        assert '86.36%' in text()
        click('Reset');view(1)
        sel('a','A7');assert 'A7' in text()
        sel('a','A3');assert 'Reference only 0' in text() and 'Selected only 18' in text()
        p.locator('td button').first.click()
        assert 'Assignment reasoning' in text()
        details=json.loads((d/'first/details.json').read_bytes())
        r=next(r for r in details['holdout'] if r['method']=='A5' and r['key']==p.input_value('#key') and r['interface']==p.input_value('#i'))
        c=next(x for x in r['competitors'] if x['id']==p.input_value('#f'))
        assert [f'{v:.3f}' for v in c['contributions']]==p.locator('.bar strong').all_text_contents()
        sel('example','protocol0');sel('example','conflict protocol0')
        view(3);sel('fold','domain');sel('fi',3)
        assert report['domain']['rows'][3]['group'] in text()
        sel('fold','family');assert report['family']['rows'][3]['group'] in text()
        sel('metric','f1')
        domain=next(x for x in report['holdout'] if x['method']=='A5')['domains']['D01']
        assert p.locator('table').first.locator('tr').nth(1).locator('td').nth(6).inner_text()==f"{domain['f1']:.2%}"
        view(4)
        for row in report['curve']['A5']:
            click(str(int(row['level']))+'%')
            assert f"{row['accuracy']:.2%}" in text()
        assert [float(q) for q in p.eval_on_selector_all('svg:first-of-type circle','els=>els.slice(0,6).map(e=>e.dataset.value)')]==[r['accuracy'] for r in report['curve']['A3']]
        for condition in ['protocol','conflict protocol','data_type','fields']:
            sel('condition',condition)
            v=next(x for x in report['stress']['rows'] if x['method']=='A5' and x['condition']==condition)
            assert f"{v['accuracy']:.2%}" in text()
        view(5)
        for state,count in [('regression',0),('improvement',18),('both wrong',9)]:
            sel('error',state);assert f'{count} records' in text()
        view(6);sel('session',2)
        assert p.locator('svg').first.locator('circle').count()==60
        assert 'similarity_matrix' in text()
        for r in report['result']['optimization']:
            sel('size',r['size']);assert f"{r['baseline']:.3f}" in text()
        view(7)
        assert p.locator('svg circle').count()==11 and p.locator('table').last.locator('tr').count()==39
        assert ' • '.join(x['method'] for x in sorted(report['result']['times'][0]['front'],key=lambda x:x['median']) if x['front']) in text()
        assert report['result']['times'][0]['state'] in text()
        for label in ['CSV','JSON']:
            with p.expect_download() as event:click(label)
            f=event.value.path()
            if label=='JSON':assert json.loads(f.read_bytes())['records']==report['result']
            else:assert [r['Method'] for r in csv.DictReader(f.open())]==[r['method'] for r in report['holdout']]
        click('Reset');click('Present')
        p.evaluate("Object.defineProperty(document.documentElement,'requestFullscreen',{value:()=>Promise.reject(new Error('test denied'))})")
        click('Fullscreen');p.locator('#tour.fallback').wait_for()
        for j in range(12):
            assert p.inner_text('#tour').startswith(str(j+1)+'/12')
            if j==6:snap('09_Presentation_Mode')
            if j<11:p.keyboard.press('ArrowRight')
        p.keyboard.press('ArrowLeft');click('Restart');click('Exit');click('Limits');click('Close')
        assert p.inner_text('#title')=='Research Overview' and not errors,errors
        browser.close()
    (d/'manifests/browser_qa.json').write_text(json.dumps(dict(sizes=sizes,views=8,scenes=12,errors=errors,engine='Edge offline')))
    print('QA passed')
if __name__=='__main__':qa(Path(sys.argv[1]))
