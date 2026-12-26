import datetime as dt
import sys
from pathlib import Path

import plotly.express as px
import streamlit as st
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from seg import sample  # noqa: E402
from seg.ledger import load  # noqa: E402
from seg.rfm import transform  # noqa: E402
from seg.run import analyse  # noqa: E402

st.set_page_config(page_title="Customer segments", layout="wide")
st.title("Customer segments by purchasing behaviour")
data = ROOT / "data" / "raw" / "online_retail.zip"


@st.cache_data
def run(snapshot, real):
    return analyse(load(data) if real else sample.make(), snapshot)


if not data.exists():
    st.warning("UCI file not found: showing a generated ledger.")
snapshot = st.date_input("Analysis date", dt.date(2011, 10, 1), dt.date(2011, 2, 1), dt.date(2011, 12, 9))
try:
    report, table, labels = run(str(snapshot), data.exists())
except ValueError as e:
    st.error(str(e))
    st.stop()
st.write(f"{report['customers']:,} customers, {report['chosen_k']} segments")
cols = st.columns(len(report["segments"]))
for col, s in zip(cols, report["segments"]):
    with col.container(border=True):
        st.subheader(s["name"])
        st.write(f"{s['customers']:,} customers")
        st.write(f"Last bought {s['recency_days']:.0f} days ago")
        st.write(f"{s['frequency']:.0f} invoices, £{s['monetary']:,.0f} (medians)")
        st.write(f"{s['repeat_30d']:.0%} bought again within 30 days")
xy = PCA(2).fit_transform(transform(table)[0])
st.plotly_chart(px.scatter(x=xy[:, 0], y=xy[:, 1], color=labels.astype(str),
                           labels={"x": "PCA 1", "y": "PCA 2", "color": "segment"}))
st.caption("PCA is for display only.")
st.subheader("Excluded rows and returns")
st.json(report["audit"])
st.download_button("Export segment summary (no customer IDs)",
                   "\n".join([",".join(report["segments"][0])] +
                             [",".join(f'"{v}"' for v in s.values()) for s in report["segments"]]),
                   "segments.csv")
