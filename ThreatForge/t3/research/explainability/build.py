"""Build external research artifacts. Never execute example source."""
import csv
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from ..dataset import HASHES as M4B, require
from ..evaluate import DEFAULT
from ..heldout.dataset import HASHES, read
from ..heldout.evaluate import evaluate
from .dashboard_data import assemble
from .diagram import svg

HERE = Path(__file__).parent
ORIGINAL = DEFAULT.parent/"M4C"/"run-20261227T082330361601Z"


def encode(data):
    return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def html(data):
    def template(name):
        return (HERE/"templates"/name).read_text(encoding="utf8")
    return (template("index.html").replace("__CSS__",template("styles.css"))
            .replace("__JS__",template("app.js"))
            .replace("__DATA__",encode(data).replace("<",r"\u003c")))


def write_csv(path, rows):
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@"))
                                 else v) for k,v in row.items()})


def build(original,root):
    require(not root.resolve().is_relative_to(HERE.resolve().parents[3]),"outside repository only")
    out = root/datetime.now(timezone.utc).strftime("run-%Y%m%dT%H%M%S%fZ")
    tables = evaluate()
    require(encode(tables)==encode(evaluate()),"repeat mismatch")
    data = assemble(original,tables)
    for a in data["examples"]:
        a["svg"] = svg(a["graph"])
    out.mkdir(parents=True)
    def write(name,s):
        (out/name).write_text(s,encoding="utf8")
    for name,rows in tables.items():
        write_csv(out/(name+".csv"),rows)
    write_csv(out/"ThreatForge_Heldout_Evaluation.csv",tables["heldout_metrics"])
    write_csv(out/"ThreatForge_Heldout_Comparison.csv",tables["heldout_comparison"])
    write("ThreatForge_Interactive_Demo.html",html(data))
    write("ThreatForge_Traceability_Graph.svg",data["examples"][0]["svg"])
    write("ThreatForge_Mapping_Explanation.json",encode(data["examples"]))
    write("heldout_summary.json",encode(dict(metrics=tables["heldout_metrics"],
                                              incomplete=tables["heldout_missing"])))
    protocol = read("protocol")
    h = dict(protocol=protocol,hashes=HASHES,records=len(tables["heldout_predictions"]),
             repeated_identically=True,missing_definition="At least one unavailable interface feature")
    write("heldout_manifest.json",encode(h))
    repo = HERE.resolve().parents[3]
    manifest = dict(heldout=h,original=original.name,original_hashes=M4B,
                    generated=out.name,python=sys.version,hardware=data["hardware"],
                    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip(),
                    dirty=bool(subprocess.check_output(["git","status","--porcelain"],cwd=repo)),
                    source_sha256={p.relative_to(repo).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                        for folder in (HERE,HERE.parent/"heldout") for p in folder.rglob("*")
                        if p.is_file() and "__pycache__" not in p.parts})
    write("ThreatForge_M4D_Manifest.json",json.dumps(manifest,indent=2))
    rows = tables["heldout_metrics"]
    summary = ["# ThreatForge · PID 07300 · Held-out evaluation",protocol["provenance"],
               "12 architectures, 48 intended links, 12 nulls. Two identical runs. All suggestions include provisional links.",
               "|Method|Correct|Precision|Recall|F1|Automatic precision|Review|Unmatched|\n"
               "|---|---|---|---|---|---|---|\n"+"\n".join(
                   f"|{r['method']}|{r['correct']}/{r['N']}|{r['TP']}/{r['TP']+r['FP']}|"
                   f"{r['TP']}/{r['linked']}|{r['f1']:.2%}|{r['correct_auto']}/{r['automatic']}|"
                   f"{r['reviews']}|{r['unmatched']}|" for r in rows),
               f"H1 minus H0 accuracy: {(rows[4]['accuracy']-rows[3]['accuracy'])*100:+.2f} points. "
               f"Incorrect automatic links changed from {rows[3]['wrong_auto']} to {rows[4]['wrong_auto']}.",
               "The smaller sample, different domains and different null rate prevent direct generalization. "
               "No settings promoted. No real-world accuracy or security assurance.",
               "Full comparison in heldout_comparison.csv. See heldout_manifest.json for methods and hashes."]
    write("ThreatForge_M4D_Research_Summary.md","\n\n".join(summary))
    for filename,dest in [("README.md","README.md"),("demo.md","ThreatForge_Judge_Demo_Script.md")]:
        write(dest,(HERE/filename).read_text(encoding="utf8"))
    print(out,flush=True)
    return out


if __name__=="__main__":
    build(Path(os.environ.get("M4C_RUN",ORIGINAL)),DEFAULT.parent/"M4D")
