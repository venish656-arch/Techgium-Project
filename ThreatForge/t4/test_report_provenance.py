import pytest
from t4.validation_demo.report import provenance


@pytest.mark.parametrize("data,phrase",[
    ({"revision":"abcd123","changes":[]},"clean working tree"),
    ({"revision":"abcd123","changes":["M file"]},"local source changes"),
    ({"changes":[]},"unavailable"),
    ({"revision":"abcd123"},"unavailable"),
    ({"revision":"abcd123","changes":None},"unavailable"),
    ({"revision":"<script>","changes":[]},"unavailable")])
def test_provenance(data,phrase):
    message=provenance(data)
    assert phrase in message and "<" not in message and "unpublished" not in message


def test_historical_dirty_is_independent(monkeypatch):
    import subprocess
    monkeypatch.setattr(subprocess,"check_output",lambda *a,**kw:b"")
    data={"revision":"f"*40,"changes":["?? old"],"counts":{"exact":729}}
    assert "local source changes" in provenance(data)
    assert data=={"revision":"f"*40,"changes":["?? old"],"counts":{"exact":729}}
