"""Build segments at a snapshot date and write the evaluation report."""
import argparse
import json
from pathlib import Path

from .cluster import dbscan_noise, fit, quartile_groups
from .ledger import clean, load
from .profile import profile
from .rfm import repeat_rate, rfm, transform
from sklearn.metrics import silhouette_score


def analyse(raw, snapshot="2011-10-01"):
    purchases, audit = clean(raw)
    table = rfm(purchases, snapshot)
    if table.empty:
        raise ValueError("No completed purchases before that date.")
    Z, _ = transform(table)
    model, by_k = fit(Z)
    segments = profile(table, model.labels_)
    segments["repeat_30d"] = [repeat_rate(purchases, snapshot, table.index[model.labels_ == c])
                              for c in segments["cluster"]]
    base = quartile_groups(table)
    report = {
        "snapshot": str(snapshot), "customers": len(table), "audit": audit,
        "baseline_quartiles": {
            "silhouette": float(silhouette_score(Z, base, sample_size=min(len(Z), 5000), random_state=0)),
            "group_sizes": [int((base == g).sum()) for g in range(4)]},
        "kmeans_by_k": by_k, "chosen_k": int(model.n_clusters), "dbscan": dbscan_noise(Z),
        "segments": segments.to_dict("records"),
    }
    return report, table, model.labels_


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/raw/online_retail.zip")
    ap.add_argument("--snapshot", default="2011-10-01")
    a = ap.parse_args()
    if not Path(a.data).exists():
        raise SystemExit(f"{a.data} not found. Download it first (see README, 'Data').")
    report, _, _ = analyse(load(a.data), a.snapshot)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/metrics.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
