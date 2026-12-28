"""Package only a fresh, explicitly selected run."""
import json
import sys
from pathlib import Path
from ..integration_research.evaluate import ROOT, inventory, sha
from .report import reports

HTML = "ThreatForge_Integration_Observatory.html"


def html(data):
    def read(name):
        return (Path(__file__).parent/"templates"/name).read_text(encoding="utf8")
    raw = json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return (read("index.html").replace("__CSS__",read("styles.css"))
            .replace("__JS__",read("app.js")+"\n"+read("analysis.js"))
            .replace("__DATA__",raw.replace("<",r"\u003c")))


def build(out):
    out = out.resolve()
    if out.parent!=ROOT.resolve() or (out/HTML).exists():
        raise ValueError("Select a new M8 experiment directory")
    m = json.loads((out/"manifests/integration_manifest.json").read_bytes())
    for n,h in m["files"].items():
        if sha(out/n)!=h:
            raise ValueError("Changed evidence "+n)
    data = {name:json.loads((out/"data"/(file+".json")).read_bytes()) for name,file in
            dict(inputs="integration_scenarios",runs="public_pipeline_results",traces="traceability",
                 relations="transformations",errors="controlled",summary="experiment_summary",
                 measured="measured_results",timing="timing").items()}
    data["env"] = m["environment"]
    reports(out,data,m)
    (out/HTML).write_text(html(data),encoding="utf8")
    inventory(out)


if __name__=="__main__":
    build(Path(sys.argv[1]))
