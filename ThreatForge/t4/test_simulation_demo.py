import json
import re
import pytest
from t4.demo.build import build, html, REPO


def payload(doc):
    return json.loads(re.search(r'<script type="application/json" id="record">(.*?)</script>',doc,re.S)[1])


def test_escaping_and_local_assets():
    sample={"reading":"</script><script>unexpected()</script>"}
    doc=html(sample)
    assert payload(doc)==sample and sample["reading"] not in doc
    assert not re.search(r'<script[^>]+src=|<link |@import|https?://(?!www.w3.org/2000/svg)|fetch\(|eval\(',doc)
    assert "unsafe-eval" not in doc and "textContent" in doc


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    return build(tmp_path_factory.mktemp("external"),quick=True)


def test_playback_scope(output):
    doc=(output/"ThreatForge_Virtual_ECU_Monitor.html").read_text(encoding="utf8")
    for label in ("Simulation Overview","Event Evidence","Reliability Evaluation",
                  "Recorded simulation playback","Defensive validation pending M6–M8"):
        assert label in doc
    assert not re.search(r"\b(PASS|FAIL)\b",doc)
    assert str(REPO) not in doc and str(output) not in doc
    assert 'value=".5"' in doc and 'value="4"' in doc and "prefers-reduced-motion" in doc


def test_recorded_data_and_summary(output):
    run=payload((output/"ThreatForge_Virtual_ECU_Monitor.html").read_text(encoding="utf8"))["scenarios"]["5"]
    events=json.loads((output/"data/simulation_events.json").read_bytes())
    summary=json.loads((output/"data/simulation_summary.json").read_bytes())[0]
    assert run["events"]==[e for e in events if e["run_id"]==run["run_id"]]
    assert len(run["events"])==27 and run["run_id"]==summary["run_id"]
    assert all(summary[k]==v for k,v in run["summary"].items())
    assert [e["value"] for e in run["events"] if e["category"]=="DISPLAY_UPDATED"]==run["inputs"]


def test_provenance_and_quick_mode(output):
    manifest=json.loads((output/"manifests/simulation_manifest.json").read_bytes())
    data=payload((output/"ThreatForge_Virtual_ECU_Monitor.html").read_text(encoding="utf8"))
    assert manifest["demonstration_runs"]=={"5":data["scenarios"]["5"]["run_id"]}
    assert manifest["backend"]=="can.interfaces.virtual.VirtualBus"
    assert manifest["independent_runs"]==len(data["durations_ms"])==5
    assert data["reliability"]==json.loads((output/"data/reliability_summary.json").read_bytes())
    assert manifest["all_runs"]["unique_channels"]==6


def test_build_refuses_repository():
    with pytest.raises(ValueError):
        build(REPO)
