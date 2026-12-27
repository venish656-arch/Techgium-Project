from copy import deepcopy
import pytest
from t3.research.dataset import load
from t3.research.evaluate import experiment
from t3.research.experiments.scoring import evaluate, summarize
from t3.research.experiments.study import numerical
from t3.research.experiments.performance import measure, workload, stats, STAGES
from t3.parser import parse_sources


def test_study():
    pool,_ = load()
    tables,_ = experiment()
    original = deepcopy(pool)
    data = numerical(pool,tables,7300)
    assert pool==original
    assert data==numerical(pool,tables,7300)
    assert len(data["ablation_by_scenario"])==54
    assert len(data["weight_sensitivity_by_scenario"])==48
    assert len(data["metadata_removal_results"])==75
    for row in data["ablation_by_scenario"]:
        base = next(r for r in tables["scenario_metrics"]
                    if r["scenario"]==row["scenario"] and r["algorithm"]=="A4")
        assert row["N"]==20 and 0<=row["accuracy"]<=1
        assert row["accuracy_effect_pp"]==pytest.approx(100*(base["accuracy"]-row["accuracy"]))
    auto = data["automatic_threshold_results"]
    assert len(auto)==11 and len(data["eligibility_threshold_results"])==10
    assert all(a["coverage"]>=b["coverage"] and a["TP"]==b["TP"] for a,b in zip(auto,auto[1:]))
    errors = data["error_breakdown"]
    assert sum(x["count"] for x in errors)==len(data["representative_errors"])==18
    assert {x["category"] for x in errors}=={"missed","wrong_pair","false_link"}
    arch = data["architecture_stability"]
    assert len(arch)==24 and len(data["scenario_stability"])==6
    gain = sum(x["gain"] for x in arch)
    assert gain==tables["overall_metrics"][3]["correct"]-tables["overall_metrics"][2]["correct"]
    for row in arch:
        assert row["omitted_gap_pp"]==pytest.approx(100*(gain-row["gain"])/115)


def test_label_isolation_and_pair_errors():
    pool,_ = load()
    d,key,a,files,fs,refs = pool[0]
    other = [(d,key,a,files,fs,dict.fromkeys(refs,"absent"))]
    altered = evaluate(other)
    assert [r["predicted"] for r in altered]==[r["predicted"] for r in evaluate(pool[:1])]
    m = summarize(altered)
    assert m["FP"]==m["FN"]==m["errors"]==5
    assert summarize([])["auto_precision"] is None


def test_stats_and_workloads():
    x = stats([1,4,2,3])
    assert x["median"]==x["mean"]==2.5 and x["iqr"]==1.5
    assert stats([])["mean"] is None and stats([1])["sd"] is None
    a,files = workload(25,40,7300)
    assert len(a.interfaces)==25 and len(parse_sources(files))==40
    raw,summary,scale = measure(3,5,7300,2)
    assert len(raw)==4 and len(summary)==8 and scale["padded_square"]==8
    assert all(r[k]>=0 for r in raw for k in STAGES)
    assert scale["repetitions"]==2 and scale["warmups"]==2
    raw,summary,scale = measure(3,5,7300,1,budget=0)
    assert not raw and scale["status"]=="timeout" and scale["pipeline"] is None
