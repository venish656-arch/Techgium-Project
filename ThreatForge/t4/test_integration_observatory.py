import json
from pathlib import Path
import pytest
from t4.integration_demo.build import html, build
from t4.integration_research.evaluate import scenarios, study


def test_frozen_inputs():
    first = scenarios()
    assert first == scenarios() and len(first)>=13
    assert len({json.dumps([s["architecture"],s["sources"]]) for s in first.values()}) == len(first)


def test_safe_embedding():
    value = {"label":"</script><script>text</script>"}
    page = html(value)
    assert value["label"] not in page
    assert json.loads(page.split('id="records">')[1].split("</script>")[0])==value
    assert all(t not in page for t in ("innerHTML","<script src","eval(","fetch(","https://"))


def test_no_build_in_git():
    with pytest.raises(ValueError):
        build(Path.cwd())


def test_trace_and_export():
    data, measured = study(scenarios())
    for sid, paths in data["traces"].items():
        actual = {r["case_id"]:r for r in measured[sid]["results"]}
        assert set(actual)=={x["id"] for x in paths if x["id"]}
        for path in paths:
            if path["id"]:
                row = actual[path["id"]]
                assert path["result"]["evidence"] == row["evidence"]
                assert row["actual"] in path["supplementary"]["explanation"]
            else:
                assert path["result"] is path["supplementary"] is None


def test_single_case_public():
    from t4.integration_research.study import inputs,pipeline
    p,r=pipeline(*inputs(scenarios()["S09"]))
    assert len(p.cases)==len(r.results)==1
    assert r.results[0].case_id==p.cases[0].id and r.results[0].status=="PASS"
