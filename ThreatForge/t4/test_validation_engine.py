"""Independent behavior checks for the internal M7 engine."""
from dataclasses import replace
import pytest
from shared.models import Plan, check_results
from t4.validation import engine
from t4.validation.observations import acquire, scenario
from t4.validation.metrics import metrics
from t4.validation_research.experiments import native_plan, subset, controlled, stable


@pytest.fixture
def p():
    return native_plan()


@pytest.mark.parametrize("expected,actual,status", [
    ("REJECT","ACCEPT","FAIL"), ("LOCKED","UNLOCKED","FAIL"),
    ("REJECT","REJECT","PASS"), ("LOCKED","LOCKED","PASS"),
    ("LOCKED","ERROR","ERROR"), ("REJECT","ERROR","ERROR")])
def test_comparator(expected, actual, status):
    assert engine.compare(expected, actual) == status


def test_invalid_comparison():
    with pytest.raises(ValueError):
        engine.compare("REJECT", None)


@pytest.mark.parametrize("kind,code,actual", [
    ("AUTHORIZATION","S011111","REJECT"), ("LENGTH","S101111","REJECT"),
    ("FRESHNESS","S110111","REJECT"), ("DEBUG_LOCK","S111111","LOCKED"),
    ("INTEGRITY","S111101","REJECT"), ("INPUT_RANGE","S111110","REJECT")])
def test_native_scenario(p, kind, code, actual):
    case = next(c for c in p.cases if c.kind == kind)
    r = acquire(case)
    assert scenario(kind)[0] == r.scenario == code
    assert r.kind == kind and r.actual == actual and not r.synthetic


def test_actual_m6_invocation(p, monkeypatch):
    from t4.policies import engine as m6
    original = m6.evaluate_all
    monkeypatch.setattr(m6, "evaluate_all", lambda x: tuple(
        replace(o, outcome="ACCEPT") if o.kind == "LENGTH" else o for o in original(x)))
    _, rows = engine.detailed(p)
    assert next(r for r in rows.values() if r["kind"] == "LENGTH")["status"] == "FAIL"


@pytest.mark.parametrize("bad", [None, 1, [], "ACCEPT", {"actual":"REJECT"}])
def test_invalid_observation(p, bad):
    public, _ = engine._evaluate(p, lambda c: bad)
    assert all(r.actual == r.status == "ERROR" for r in public.results)


@pytest.mark.parametrize("field,value", [("scenario","wrong"),("kind","wrong"),
                                         ("actual","LOCKED"),("explanation","<tag>")])
def test_incompatible_reading(p, field, value):
    _, rows = engine._evaluate(p, lambda c: replace(acquire(c), **{field:value}))
    assert rows[p.cases[0].id]["status"] == "ERROR"


def test_duplicate_policy_observation(p, monkeypatch):
    from t4.policies import engine as m6
    original = m6.evaluate_all
    monkeypatch.setattr(m6,"evaluate_all",lambda x: original(x)*2)
    assert all(r.status == "ERROR" for r in engine.validate_plan(p).results)


def test_local_exception(p):
    def provider(c):
        if c.id == p.cases[0].id:
            raise RuntimeError("private detail")
        return acquire(c)
    results, rows = engine._evaluate(p, provider)
    assert "private detail" not in str(rows)
    assert [r.status for r in results.results] == ["ERROR"]+["PASS"]*5


def test_interrupt_propagates(p):
    def interrupt(c):
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        engine._evaluate(p, interrupt)


@pytest.mark.parametrize("indices", [[],[2],[0,3],[5,4,3,2,1,0],[0,0,1]])
def test_arbitrary_lists(p, indices):
    cases = [p.cases[i].model_copy(update={"id":f"New{j}"}) for j,i in enumerate(indices)]
    plan = subset(p, cases)
    snapshot = plan.model_dump()
    result = engine.validate_plan(plan)
    assert [r.case_id for r in result.results] == [c.id for c in cases]
    assert check_results(plan,result) == result and plan.model_dump() == snapshot
    assert all(type(r.duration_ms) is int and r.duration_ms >= 0 for r in result.results)


@pytest.mark.parametrize("problem", ["missing","duplicate","unknown","status"])
def test_shared_rejections(p, problem):
    r = engine.validate_plan(p)
    if problem == "missing":
        r.results.pop()
    elif problem == "duplicate":
        r.results[-1] = r.results[0]
    elif problem == "unknown":
        r.results[0].case_id = "Unknown"
    else:
        r.results[0].status = "FAIL"
    with pytest.raises(ValueError):
        check_results(p,r)


@pytest.mark.parametrize("field,value", [("threat_id","Unknown"),("expected","LOCKED")])
def test_invalid_plan(p, field, value):
    setattr(p.cases[0],field,value)
    with pytest.raises(ValueError):
        engine.validate_plan(p)


def test_review_only_and_links(p):
    links = engine.trace(p)
    assert len([x for x in links.values() if not x["cases"]]) == 2
    for c in p.cases:
        assert c.id in links[c.threat_id]["cases"]
        assert links[c.threat_id]["interface"] == next(t.interface_id for t in p.threats if t.id == c.threat_id)


@pytest.mark.parametrize("status", ["unmatched","review"])
def test_mapping_uncertainty(p,status):
    m = p.mappings[0]
    m.status = status
    if status == "unmatched":
        m.function_id = m.score = None
    else:
        m.score = .6
    links = engine.trace(p)
    for row in links.values():
        if row["interface"] == m.interface_id:
            assert row["mapping"] == status
            assert bool(row["source"]) == (status == "review")


def test_evidence_stability(p):
    first = stable(engine.detailed(p)[1])
    assert first == stable(engine.detailed(p)[1])
    for r in first.values():
        assert r["expected"] in r["evidence"] and r["actual"] in r["explanation"]
        assert r["observation"] == r["scenario"]+":"+r["kind"]


@pytest.mark.parametrize("code,coverage,satisfaction", [
    ("000000",1,1),("111111",1,0),("222222",0,None),("012012",2/3,.5),("",None,None)])
def test_metric_denominators(p,code,coverage,satisfaction):
    plan = subset(p,p.cases[:len(code)])
    r,_ = controlled(plan,code)
    m = metrics(plan,r)
    assert (m["coverage"],m["satisfaction"]) == (coverage,satisfaction)
    assert m["completeness"] == (1 if code else None)
