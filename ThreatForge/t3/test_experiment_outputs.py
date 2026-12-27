"""Optional completed-run validation. No plotting dependency needed."""
import csv
import json
import os
import struct
import xml.etree.ElementTree as ET
from pathlib import Path
import pytest

from t3.research.dataset import HASHES


def test_artifacts():
    if "M4C_RUN" not in os.environ:
        pytest.skip("Set M4C_RUN to a rendered experiment directory")
    root = Path(os.environ["M4C_RUN"])
    manifest = json.loads((root/"manifests/experiment_manifest.json").read_text())
    assert manifest["sha256"]==HASHES
    assert set(manifest["files"])=={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    for path in (root/"data").glob("*.csv"):
        with path.open(encoding="utf-8-sig",newline="") as stream:
            reader = csv.DictReader(stream)
            assert reader.fieldnames and all(None not in row for row in reader)
    charts = root/"charts"
    titles = ["algorithm_comparison","scenario_accuracy_heatmap","feature_ablation",
              "weight_sensitivity","missing_metadata","threshold_sensitivity","precision_coverage",
              "computational_scalability","runtime_breakdown","error_distribution"]
    for j,title in enumerate(titles,1):
        path = charts/f"{j:02}_{title}"
        svg = ET.parse(path.with_suffix(".svg")).getroot()
        assert svg.tag.endswith("svg") and "synthetic" in "".join(svg.itertext())
        png = path.with_suffix(".png").read_bytes()
        assert png.startswith(b"\x89PNG") and struct.unpack(">II",png[16:24])==(4200,2400)
    report = root/"reports"
    for name in ("ThreatForge_M4C_Research_Report","ThreatForge_Research_Overview"):
        assert (report/(name+".pdf")).read_bytes().startswith(b"%PDF")
    assert (report/"ThreatForge_Research_Overview.png").stat().st_size>0
    assert (report/"ThreatForge_M4C_Research_Report.md").stat().st_size>0
    with (root/"data/overall_metrics.csv").open(encoding="utf-8-sig") as stream:
        values = list(csv.DictReader(stream))
    content = (charts/"01_algorithm_comparison.svg").read_text(encoding="utf8")
    for r in values:
        for k in ("accuracy","precision","recall","f1"):
            assert f">{float(r[k])*100:.1f}<" in content
