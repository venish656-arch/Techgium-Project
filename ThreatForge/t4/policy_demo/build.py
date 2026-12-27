"""Package precomputed observations into one portable HTML file."""
import json
from pathlib import Path
from ..policies.evaluate import evaluate, inventory, ROOT


def html(study: dict) -> str:
    """Embed inert JSON, escaping markup delimiters before script insertion."""
    def source(name):
        return (Path(__file__).parent/"templates"/name).read_text(encoding="utf8")
    payload = {k:v for k,v in study.items() if k not in ("flat","named")}
    payload["named"] = [r["id"] for r in study["named"]]
    data = json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return (source("index.html").replace("__CSS__",source("styles.css"))
            .replace("__JS__",source("app.js")).replace("__DATA__",data.replace("<",r"\u003c")))


def build(root: Path = ROOT) -> Path:
    """Run an independent evaluation and return the new lab directory."""
    out,study = evaluate(root,"t4.policy_demo.build")
    (out/"ThreatForge_Defensive_Policy_Lab.html").write_text(html(study),encoding="utf8")
    inventory(out)
    return out


if __name__=="__main__":
    print(build())
