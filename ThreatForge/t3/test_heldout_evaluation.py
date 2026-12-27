from inspect import signature
from t3.research.heldout import dataset as d
from t3.research.heldout.evaluate import evaluate, predictions
from t3.research.dataset import identity, load


def test_frozen_scope_and_separation():
    pool = d.load()
    assert len(pool)==12 and sum(len(a.interfaces) for _,_,a,*_ in pool)==60
    names = {f.name for _,_,a,_,fs,_ in load()[0] for f in fs}
    for _,_,a,_,fs,truth in pool:
        assert set(truth)=={i.id for i in a.interfaces}
        assert list(truth.values()).count(None)==1
        assert len(set(truth.values()))==5
        assert set(truth.values())-{None} <= {identity(f) for f in fs}
        assert not names.intersection(f.name for f in fs)


def test_frozen_files_reject_changes(tmp_path,monkeypatch):
    import pytest
    for k in d.HASHES:
        assert d.read(k)
    monkeypatch.setattr(d,"__file__",str(tmp_path/"dataset.py"))
    (tmp_path/"data").mkdir()
    (tmp_path/"data/protocol.json").write_text("{}")
    with pytest.raises(ValueError):
        d.read("protocol")


def test_repeat_and_denominators():
    t = evaluate()
    assert t==evaluate() and len(t["heldout_predictions"])==420
    assert len(t["heldout_by_architecture"])==84
    for r in t["heldout_metrics"]:
        assert (r["N"],r["linked"],r["nulls"])==(60,48,12)
        assert r["accuracy"]==(r["TP"]+r["TN"])/60
        assert r["automatic"]+r["reviews"]+r["unmatched"]==60
        assert r["wrong_auto"]+r["wrong_review"]==r["FP"]
        assert r["missed"]==r["unmatched"]-r["TN"]
        assert r["FN"]==r["linked"]-r["TP"]


def test_prediction_boundary():
    assert list(signature(predictions).parameters)==["a","fs"]
    _,_,a,_,fs,refs=d.load()[0]
    before=predictions(a,fs)
    refs.clear()
    assert predictions(a,fs)==before
    assert all("reference" not in row and "predicted" not in row
               for row in evaluate()["reviewer_inputs"])
