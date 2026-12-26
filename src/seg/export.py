"""Export month-by-month segment summaries (no customer rows) for the web page in docs/."""
import json
from pathlib import Path

import pandas as pd

from .ledger import clean, load
from .rfm import transform
from .run import analyse

SNAPSHOTS = [f"2011-{m:02d}-01" for m in range(3, 13)]


def snapshot_data(raw, date):
    report, table, labels = analyse(raw, date)
    Z, scaler = transform(table)
    total = table["monetary"].sum()
    last_day = pd.to_datetime(raw["InvoiceDate"]).max()
    complete = last_day >= pd.Timestamp(date) + pd.Timedelta(days=30)  # else the 30-day rate would be cut short
    segments = []
    for s in report["segments"]:
        mine = labels == s["cluster"]
        segments.append({
            "name": s["name"], "customers": s["customers"], "recency_days": s["recency_days"],
            "frequency": s["frequency"], "monetary": round(s["monetary"], 2),
            "revenue_share": float(table["monetary"][mine].sum() / total),
            "repeat_30d": s["repeat_30d"] if complete else None,
            "centre": Z[mine].mean(axis=0).round(5).tolist(),
        })
    segments.sort(key=lambda s: -s["monetary"])
    return {"date": date, "customers": report["customers"], "segments": segments,
            "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist()}


def site_data(raw, dates=SNAPSHOTS):
    return {"audit": clean(raw)[1], "snapshots": [snapshot_data(raw, d) for d in dates]}


if __name__ == "__main__":
    data = site_data(load("data/raw/online_retail.zip"))
    Path("docs/data.json").write_text(json.dumps(data, separators=(",", ":")))
    print("wrote docs/data.json", [(s["date"], len(s["segments"])) for s in data["snapshots"]])
