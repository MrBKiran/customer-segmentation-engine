import pandas as pd
import pytest

from seg import sample
from seg.cluster import fit
from seg.ledger import clean
from seg.rfm import rfm, transform
from seg.run import analyse

COLS = ["InvoiceNo", "StockCode", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def ledger(rows):
    return pd.DataFrame([(i, "S", q, d, p, c, "X") for i, q, d, p, c in rows], columns=COLS)


def test_worked_example_and_exclusions():
    df = ledger([
        ("1", 1, "2011-06-01", 10.0, "A"), ("1", 2, "2011-06-01", 10.0, "A"),
        ("2", 1, "2011-06-07", 50.0, "A"),
        ("C3", -1, "2011-06-08", 50.0, "A"), ("4", 1, "2011-06-08", 5.0, None),
        ("5", 1, "2011-06-10", 99.0, "A"),  # on the cutoff: not visible
    ])
    purchases, audit = clean(df)
    r = rfm(purchases, "2011-06-10").loc["A"]
    assert (r.recency_days, r.frequency, r.monetary) == (3, 2, 80)
    assert audit["cancellation_lines"] == 1 and audit["missing_customer_id"] == 1
    assert audit["excluded_return_value"] == -50


def test_identical_customers_rejected():
    df = ledger([(str(i), 1, "2011-06-01", 10.0, f"C{i}") for i in range(20)])
    with pytest.raises(ValueError, match="Insufficient variation"):
        fit(transform(rfm(clean(df)[0], "2011-07-01"))[0])


def test_end_to_end_on_generated_ledger():
    report, table, labels = analyse(sample.make(), "2011-10-01")
    assert sum(s["customers"] for s in report["segments"]) == len(table) == len(labels)
    assert 0 <= report["dbscan"]["noise_share"] <= 1
