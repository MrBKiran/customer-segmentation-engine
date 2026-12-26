"""Clean the invoice ledger and keep an audit of everything excluded."""
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def load(path):
    """Read the UCI workbook (or the zip holding it) once, then reuse a Parquet cache."""
    path = Path(path)
    cache = path.with_name("online_retail.parquet")
    if cache.exists():
        return pd.read_parquet(cache)
    text = {c: str for c in ("InvoiceNo", "StockCode", "CustomerID", "Country")}
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z, z.open("Online Retail.xlsx") as f:
            df = pd.read_excel(f, usecols=COLUMNS, dtype=text)
    else:
        df = pd.read_excel(path, usecols=COLUMNS, dtype=text)
    df.to_parquet(cache)
    return df


def clean(df):
    """Return (completed positive purchases, audit counts and returns summary)."""
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["revenue"] = df["Quantity"] * df["UnitPrice"]
    no_id = df["CustomerID"].isna()
    cancelled = df["InvoiceNo"].astype(str).str.startswith("C")
    returned = ~cancelled & (df["Quantity"] <= 0)
    bad_price = ~cancelled & ~returned & (df["UnitPrice"] <= 0)
    keep = ~(no_id | cancelled | returned | bad_price)
    audit = {
        "rows": len(df),
        "kept": int(keep.sum()),
        "missing_customer_id": int(no_id.sum()),
        "cancellation_lines": int(cancelled.sum()),
        "nonpositive_quantity_lines": int(returned.sum()),
        "nonpositive_price_lines": int(bad_price.sum()),
        "excluded_return_value": float(np.round(df.loc[cancelled | returned, "revenue"].sum(), 2)),
        # not removed: identical lines can be genuine repeat scans, so they are only reported
        "identical_lines_kept": int(df[keep].duplicated(COLUMNS).sum()),
    }
    return df[keep].copy(), audit
