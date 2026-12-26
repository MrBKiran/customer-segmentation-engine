"""The web page in docs/ must give the same answers as the Python code. Needs Node; skipped without it."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from seg import sample
from seg.export import snapshot_data
from seg.profile import profile
from seg.run import analyse

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def js(expression, data):
    code = ("const M=require('./docs/model.js');const d=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            f"console.log(JSON.stringify({expression}))")
    out = subprocess.run(["node", "-e", code], input=json.dumps(data), capture_output=True, text=True,
                         check=True, cwd=ROOT)
    return json.loads(out.stdout)


def test_browser_places_customers_in_their_own_segment():
    raw = sample.make()
    _, table, labels = analyse(raw, "2011-10-01")
    snap = snapshot_data(raw, "2011-10-01")
    rows = table[["recency_days", "frequency", "monetary"]].to_numpy().tolist()
    got = js("d.rows.map(r => M.nearest(d.s, ...r))", {"s": snap, "rows": rows})
    sizes = [sum(g == i for g in got) for i in range(len(snap["segments"]))]
    assert sizes == pytest.approx([s["customers"] for s in snap["segments"]], abs=max(2, len(labels) // 100))
    assert sum(s["revenue_share"] for s in snap["segments"]) == pytest.approx(1)


def test_two_alike_clusters_get_different_names():
    table = pd.DataFrame({"recency_days": [5, 6, 90, 95], "frequency": [9, 8, 1, 1], "monetary": [900, 800, 10, 12]})
    assert profile(table, np.array([0, 1, 2, 3]))["name"].is_unique
