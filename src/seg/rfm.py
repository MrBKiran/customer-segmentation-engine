"""Recency, frequency, monetary features at a snapshot date."""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


def rfm(purchases, snapshot):
    """Only invoices strictly before the snapshot are visible."""
    snapshot = pd.Timestamp(snapshot)
    past = purchases[purchases["InvoiceDate"] < snapshot]
    g = past.groupby("CustomerID")
    return pd.DataFrame({
        "recency_days": (snapshot.normalize() - g["InvoiceDate"].max().dt.normalize()).dt.days,
        "frequency": g["InvoiceNo"].nunique(),
        "monetary": g["revenue"].sum(),
    })


def transform(table, scaler=None):
    logged = np.log1p(table[["recency_days", "frequency", "monetary"]].to_numpy(float))
    scaler = scaler or StandardScaler().fit(logged)
    return scaler.transform(logged), scaler


def repeat_rate(purchases, snapshot, customers, days=30):
    """Share of the given customers who bought again in the `days` after the snapshot."""
    start = pd.Timestamp(snapshot)
    later = purchases[(purchases["InvoiceDate"] >= start)
                      & (purchases["InvoiceDate"] < start + pd.Timedelta(days=days))]
    return float(pd.Index(customers).isin(later["CustomerID"]).mean())
