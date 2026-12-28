"""Build only from an explicit verified external research directory."""
import json
import sys
from pathlib import Path
from ..validation_research.evaluate import ROOT, digest, inventory
from .report import reports

HTML = "ThreatForge_Validation_Lab.html"


def html(payload):
    templates = Path(__file__).parent/"templates"

    def read(name):
        return (templates/name).read_text(encoding="utf8")

    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return (read("index.html").replace("__CSS__", read("styles.css"))
            .replace("__JS__", read("app.js")+"\n"+read("research.js"))
            .replace("__DATA__", data.replace("<", r"\u003c")))


def build(out):
    out = out.resolve()
    if out.parent != ROOT.resolve() or (out/HTML).exists():
        raise ValueError("Expected a fresh M7 run")
    manifest = json.loads((out/"manifests/validation_manifest.json").read_bytes())
    for n, h in manifest["files"].items():
        if digest(out/n) != h:
            raise ValueError("Changed input "+n)

    def read(name):
        return json.loads((out/"data"/(name+".json")).read_bytes())

    payload = dict(**read("profiles"), summary=read("experiment_summary"),
                   native=read("native_validation_evidence"), restored=read("restored"),
                   timing=read("timing"), links=read("traceability"), reference=manifest["reference"])
    ids = payload["summary"]["ids"]
    for code, indexes in payload["profiles"].items():
        if [payload["bank"][i]["id"] for i in indexes] != ids:
            raise ValueError("Broken join in "+code)
    reports(out, payload, manifest)
    (out/HTML).write_text(html(payload), encoding="utf8")
    inventory(out)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
