"""Generated ledger for tests and the offline demo. Not real customers."""
import numpy as np
import pandas as pd


def make(customers=200, seed=0):
    rng = np.random.default_rng(seed)
    rows, invoice = [], 500000
    for c in range(customers):
        for _ in range(int(rng.integers(1, 8))):
            invoice += 1
            day = pd.Timestamp("2011-01-01") + pd.Timedelta(days=int(rng.integers(0, 330)))
            for _ in range(int(rng.integers(1, 4))):
                rows.append((str(invoice), "SKU", int(rng.integers(1, 10)), day,
                             float(rng.uniform(1, 30).__round__(2)), f"F{c:04d}", "Nowhere"))
    return pd.DataFrame(rows, columns=["InvoiceNo", "StockCode", "Quantity", "InvoiceDate",
                                       "UnitPrice", "CustomerID", "Country"])
