"""Produce exact Python presets. No reference annotation enters a solver."""
import csv
import json
from pathlib import Path
from shared.samples import sample, sources, Architecture
from t3.adapter import analyze
from t3.matcher import assign, similarity_matrix
from ..dataset import load, identity, require
from ..heldout import dataset
from ..heldout.evaluate import METHODS
from ..experiments.scoring import BASE, WEIGHTS, ABLATIONS, solve, score
from .explanations import inspect
from .traceability import graph, export

PRESETS = {"Production":{}, "Equal weights":{"weights":WEIGHTS[1]},
           "Name dominant":{"weights":WEIGHTS[2]}, "Field dominant":{"weights":WEIGHTS[5]},
           "Remove protocol":{"weights":ABLATIONS[2]}, "Available features":{"strategy":"M1"},
           "Evidence-aware":{"strategy":"M2"}, "Eligibility 0.65":{"eligibility":.65},
           "Automatic 0.90":{"auto":.9}}
CHARTS = {
    "Algorithms":("overall_metrics","algorithm","accuracy"),
    "Feature ablation":("ablation_results","config","accuracy"),
    "Weight sensitivity":("weight_sensitivity","config","accuracy"),
    "Missing metadata":("missing_metadata_results","strategy","accuracy"),
    "Eligibility":("eligibility_threshold_results","threshold","f1"),
    "Precision vs coverage":("automatic_threshold_results","coverage","auto_precision"),
    "Scalability":("scalability_summary","interfaces","pipeline"),
    "Errors":("error_breakdown","category","count"),
    "Stability":("architecture_stability","architecture","omitted_gap_pp")}


def preset(a, fs, options):
    w, strategy = options.get("weights",BASE), options.get("strategy","M0")
    matrix = {i.id:{f.id:score(i,f,w,strategy)[0] for f in fs} for i in a.interfaces}
    return dict(weights=w,strategy=strategy,eligibility=options.get("eligibility",.5),
                auto=options.get("auto",.75),matrix=matrix,rows=solve(a.interfaces,fs,**options))


def example(group,key,a,files,refs):
    plan = analyze(a,files)
    fs = plan.functions
    presets = {label:preset(a,fs,opts) for label,opts in PRESETS.items()}
    matrix = similarity_matrix(a.interfaces,fs)
    prod = presets["Production"]
    require(prod["matrix"]==matrix and
            [(m.interface_id,m.function_id,m.status,m.score) for m in plan.mappings]==
            [(r["interface"],r["function"],r["status"],r["score"]) for r in prod["rows"]],key)
    names = {identity(f):f.id for f in fs}
    greedy = [dict(interface=m.interface_id,function=m.function_id,status=m.status,score=m.score)
              for m in assign(matrix,greedy=True)]
    return dict(group=group,key=key,rows=inspect(a,fs,plan.mappings),functions=fs_as_dict(fs),
                graph=export(graph(a,plan)),presets=presets,greedy=greedy,
                refs={i:names[f] if f else None for i,f in refs.items()} if refs else None)


def fs_as_dict(fs):
    return {f.id:f.model_dump() for f in fs}


def read(root,name):
    with (root/"data"/(name+".csv")).open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def assemble(root,tables):
    meta = json.loads((root/"manifests/experiment_manifest.json").read_bytes())
    charts = {k:dict(x=x,y=y,rows=read(root,file)) for k,(file,x,y) in CHARTS.items()}
    original = (charts["Algorithms"]["rows"]+
                charts["Missing metadata"]["rows"][1:3]+charts["Weight sensitivity"]["rows"][1:2])
    comparison = []
    for method,old,new in zip(METHODS,original,tables["heldout_metrics"],strict=True):
        for label,row in (("M4B/C",old),("Held-out",new)):
            comparison.append(dict(dataset=label,method=method,**{k:row[k] for k in
                "N correct accuracy precision recall f1 auto_precision coverage wrong_auto reviews unmatched".split()}))
    tables["heldout_comparison"] = comparison
    examples = [example("Fixture","CAN Speed / UART Status",sample(Architecture),sources(),None)]
    for kind,pool in [("M4B",load()[0]),("Held-out",dataset.load())]:
        for domain,key,a,files,_,refs in pool:
            examples.append(example(kind,key+(" · "+domain if kind=="Held-out" else ""),a,files,refs))
    return dict(examples=examples,charts=charts,hardware=meta["hardware"],run=root.name,
                comparison=comparison,scenarios=read(root,"scenario_metrics"),
                held=tables["heldout_by_architecture"])
