"""Public boundary tests. No public validate replacement."""
import inspect
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
import pytest
from shared.models import Plan, Results, check_results
from t4 import adapter, validation
from t4.policies import engine as m6
from t4.integration_research.study import (pipeline,inputs,semantic,instrument,
                                            negatives,containment)
from t4.integration_research.scenarios import scenarios
from t4.validation.metrics import metrics


@pytest.fixture
def pair():
    return pipeline(*inputs(scenarios()["S00"]))


def test_signature():
    assert adapter.MODE == "implemented"
    assert list(inspect.signature(adapter.validate).parameters)==["plan"]
    assert adapter.validate.__annotations__ == {"plan":Plan,"return":Results}


def test_native_calls(pair):
    p,r = pair
    before = p.model_dump()
    with patch.object(validation,"validate_plan",wraps=validation.validate_plan) as spy, \
            patch.object(m6,"evaluate_all",wraps=m6.evaluate_all) as read:
        out = adapter.validate(p)
    spy.assert_called_once_with(p)
    assert read.call_count==len(p.cases) and p.model_dump()==before
    assert type(out) is Results and out.version=="1.0" and semantic(out)==semantic(r)


def test_no_answer_files_or_research_imports(pair):
    script = """
import sys
from shared.models import Plan
from t4.adapter import validate
assert not any(k.startswith(('t3.', 't4.integration_', 't4.validation_research','playwright','http.server','shared.samples')) for k in sys.modules)
plan=Plan.model_validate_json(sys.stdin.read())
def deny(event,args):
    if event=='open':
        raise PermissionError('no file reads')
sys.addaudithook(deny)
r=validate(plan)
assert len(r.results)==6 and all(x.status=='PASS' and 'MOCK' not in x.evidence for x in r.results)
"""
    subprocess.run([sys.executable,"-c",script],input=pair[0].model_dump_json(),text=True,check=True)


def test_handover():
    code=(Path(__file__).parent/"INTEGRATION.md").read_text(encoding="utf8").split("~~~python")[1].split("~~~")[0]
    # Only this repository's handover example. No supplied source is executed.
    assert "check_results(plan, validate(plan))" in code
    from shared.models import Architecture, check_plan
    from shared.samples import sample, sources
    from t3.adapter import analyze
    architecture, files = sample(Architecture), sources()
    plan = check_plan(architecture, files, analyze(architecture, files))
    results = check_results(plan, adapter.validate(plan))
    payload = results.model_dump_json()
    assert check_results(plan, Results.model_validate_json(payload)) == results
    assert len({row.case_id for row in results.results})==6


@pytest.mark.parametrize("mode",["different","exception","identity","malformed","missing","two exceptions"])
def test_isolation(pair,mode):
    p,r = pair
    item = next(x for x in containment(p,r) if x["mode"]==mode)
    assert item["ok"]
    assert item["records"]["K1"]["status"]==("FAIL" if mode=="different" else "ERROR")
    assert item["records"]["K1"]["actual"]!=p.cases[0].expected
    assert "private-sentinel" not in str(item)
    assert semantic(adapter.validate(p))==semantic(r)


def test_all_unavailable(pair):
    p,_ = pair
    r=instrument(p,"exception",{c.id for c in p.cases})
    assert metrics(p,r)["coverage"]==0 and metrics(p,r)["satisfaction"] is None


def test_mixed(pair):
    p,_ = pair
    m=metrics(p,instrument(p,"missing",{"K1","K2"}))
    assert m["coverage"]==4/6 and m["satisfaction"]==1 and m["completeness"]==1


def test_negative_boundaries(pair):
    rejected=negatives(*pair)
    assert len(rejected)==12 and all(rejected.values())


def test_reject_invalid_plan(pair):
    pair[0].cases[0].threat_id="Missing"
    with pytest.raises(ValueError):
        adapter.validate(pair[0])


def test_return_guard(pair,monkeypatch):
    p,r = pair
    r.results.pop()
    monkeypatch.setattr(validation,"validate_plan",lambda plan:r)
    with pytest.raises(ValueError):
        adapter.validate(p)
