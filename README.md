# Customer Segmentation Engine

**Live page:** https://mrbkiran.github.io/customer-segmentation-engine/

## What it does

A shop wants to treat different kinds of customers differently. This project reads a year of invoices and groups customers by three things: how recently they bought, how often, and how much they spent. Each group gets a name from its values, such as "Lapsed, repeat, high-spend", along with its size and how many of its customers bought again in the next 30 days.

You can move the analysis date to see how the groups change over time.

## Architecture

```mermaid
flowchart TD
    xlsx[("Online Retail invoices")] --> ledger["ledger.py<br/>keep completed purchases"]
    ledger --> rfm["rfm.py<br/>recency, frequency, spend<br/>before the chosen date"]
    rfm --> cluster["cluster.py<br/>K-Means, k = 2 to 8"]
    cluster --> profile["profile.py<br/>name each group"]
    profile --> run["run.py<br/>report"]
    run --> app["Streamlit app"]
    run --> export["export.py<br/>ten monthly dates"]
    export --> json[("docs/data.json<br/>group summaries only")]
    json --> page["Web page"]
```

| File | What it does |
|---|---|
| `src/seg/ledger.py` | Loads invoices, drops cancellations, returns and unknown customers, and counts what it dropped |
| `src/seg/rfm.py` | Builds the three features using only invoices before the analysis date |
| `src/seg/cluster.py` | K-Means over several group counts, a quartile-rule baseline and a DBSCAN noise check |
| `src/seg/profile.py` | Turns each cluster into median values and a readable name |
| `src/seg/run.py` | Puts the steps together and writes `reports/metrics.json` |
| `src/seg/export.py` | Precomputes the summaries the web page shows |
| `app/streamlit_app.py` | Pick a date, see the groups and a 2D plot |
| `docs/` | The web page: group summaries, and which group a customer you describe falls into |

## Setup (Windows PowerShell, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m seg.run
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

Tests run offline on generated examples and need no account.

## Data

Download [Online Retail](https://archive.ics.uci.edu/static/public/352/online+retail.zip) (UCI 352, Daqing Chen, CC BY 4.0) to `data/raw/online_retail.zip`. Customer-level rows are not committed.

## Results

Snapshot 2011-10-01, 3,616 customers. K-Means k=4: silhouette 0.369,
seed agreement (ARI) 0.990. Quartile-rule baseline silhouette: 0.212.
DBSCAN marks 2.4% as noise.

| segment | customers | days since purchase | invoices | spend | bought again in 30 days |
|---|---|---|---|---|---|
| Recent, repeat, high-spend | 613 | 15 | 8 | £3,070 | 56% |
| Lapsed, repeat, high-spend | 1011 | 72 | 3 | £982 | 30% |
| Lapsed, occasional, low-spend | 1344 | 170 | 1 | £237 | 13% |
| Recent, occasional, low-spend | 648 | 9 | 2 | £572 | 24% |

k=2 has a higher silhouette (0.427) but two groups are too coarse to act on, so k is chosen from 3 upward.

Full run record: `reports/metrics.json`.

## Limitations

Only completed positive purchases count; returns are reported separately. Segments are descriptive, and the 30-day repeat rate is observed, not predicted.

## Web page

`docs/` is a static page. It shows segment summaries for ten monthly dates. No individual customer rows are published.

```
python -m http.server -d docs
```

Then open http://localhost:8000. To refresh the page's data, install `requirements-dev.txt` and run `python -m seg.export` with `PYTHONPATH=src`. `tests/test_site.py` checks the page against the Python code and needs Node.
