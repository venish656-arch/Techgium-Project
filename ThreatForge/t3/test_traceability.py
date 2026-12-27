import pytest
from shared.samples import sample, sources, Architecture
from t3.adapter import analyze
from t3.research.dataset import load
from t3.research.explainability.traceability import graph, export, trace, interface_for, validate, PENDING


def fixture():
    a=sample(Architecture)
    return a,analyze(a,sources())


def test_id_based_trace():
    a,p=fixture()
    p.cases.reverse()
    p.threats.reverse()
    p.mappings.reverse()
    g=graph(a,p)
    assert len(g)==29 and len(g.edges)==28
    assert interface_for(g,"K1")=="interface:I1"
    assert {"component:C1","component:C2","function:F1","control:H1","case:K1"}<=set(trace(g,"I1"))
    assert "case:K6" not in trace(g,"I1")
    assert g.nodes["review:H6"]["review_only"]
    assert list(g.successors("review:H6"))==["control:H6"]
    assert not any(k.startswith("review:") for k in g.successors("function:F1"))


def test_pending_only():
    a,p=fixture()
    data=export(graph(a,p))
    assert data["counts"]["pending"]==6
    for n in data["nodes"]:
        assert "verdict" not in n
        if n["kind"]=="case":
            assert n["status"]==PENDING


def test_provisional_and_unmatched():
    _,_,a,files,_,_=next(x for x in load()[0] if x[1]=="D4-Comfort")
    g=graph(a,analyze(a,files))
    assert g.nodes["interface:U561"]["status"]=="review"
    assert "function:F2" in trace(g,"U561")
    assert not any(x.startswith("function:") for x in trace(g,"U672"))


def test_invalid_case_and_reuse():
    a,p=fixture()
    p.cases.pop()
    with pytest.raises(ValueError):
        graph(a,p)
    a,p=fixture()
    p.mappings[1].function_id=p.mappings[0].function_id
    with pytest.raises(ValueError):
        graph(a,p)


def test_graph_orphans_and_edge_types():
    a,p=fixture()
    g=graph(a,p)
    g.remove_edge("review:H1","control:H1")
    with pytest.raises(ValueError):
        validate(g)
    g=graph(a,p)
    g.add_edge("function:F1","review:H1",type="reviews")
    with pytest.raises(ValueError):
        validate(g)
