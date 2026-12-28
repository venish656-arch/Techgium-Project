from .protocol import Path,raw,read
import sys
NAME='ThreatForge_Research_Observatory.html'

def safe(data):
    return raw(data).replace('<',chr(92)+'u003c').replace('>',chr(92)+'u003e').replace('&',chr(92)+'u0026')

def build(d):
    data=read(d/'research_summary.json')
    for k in ['details','examples']:data[k]=read(d/f'first/{k}.json')
    page=Path(__file__).with_name('shell.tpl').read_text(encoding='utf8')
    app=Path(__file__).with_name('observatory.js').read_text(encoding='utf8')
    (d/NAME).write_text(page.replace('@APP@',app).replace('@DATA@',safe(data)),encoding='utf8')
if __name__=='__main__':build(Path(sys.argv[1]))
