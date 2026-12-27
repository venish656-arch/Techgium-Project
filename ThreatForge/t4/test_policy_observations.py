"""Evidence identity, boundaries and demonstration semantics."""
import pytest

from t4.policies.evaluate import communication, evaluate, REPO
from t4.policies.scenarios import states, record, NAMED


def test_stable_state_and_observation_keys():
    seen = set()
    for profile in states():
        state = record(profile)
        key = state["id"]
        assert key == "S" + "".join(str(int(b)) for b in state["inputs"].values())
        for row in state["observations"]:
            assert row["scenario"] == key
            assert row["observation_id"] == key + ":" + row["kind"]
            assert not {"expected", "verdict", "status"}.intersection(row)
            seen.add(row["observation_id"])
    assert len(seen) == 384


def test_named_profile_set():
    assert [key for key, _ in NAMED] == [
        "S111111", "S011111", "S101111", "S110111", "S111011",
        "S111101", "S111110", "S010101", "S000000",
    ]


def test_separate_post_delivery_policy():
    demo = communication()
    run = demo["communication"]
    assert run["status"] == "complete" and run["opened"] == run["closed"] == 3
    assert run["summary"]["final_value"] == 21
    assert len(run["events"]) == 7
    display, = [e for e in run["events"] if e["category"] == "DISPLAY_UPDATED"]
    assert display["value"] == 21 and display["event_id"] == demo["display_event_id"]
    assert all("outcome" not in e for e in run["events"])
    assert demo["policy"]["id"] == "S011111"
    assert demo["policy"]["observations"][0]["outcome"] == "REJECT"


def test_external_outputs_only():
    with pytest.raises(ValueError, match="external"):
        evaluate(REPO)
