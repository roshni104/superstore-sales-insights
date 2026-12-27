# Superstore Insights — Sales & Profitability Dashboard

An original retail analytics project that explores 9,994 sales records using Python, Pandas, Plotly and Dash.

## Open the dashboard

**No installation:** [Browser dashboard (GitHub Pages)](https://roshni104.github.io/superstore-sales-insights/). GitHub Pages may take several minutes after a deployment to become reachable.

If the hosted link is still building, open [index.html](index.html), download the raw file, and double-click it to open the interactive standalone edition in an up-to-date browser. The dataset is embedded, so no connection or Python server is required. The browser edition has single-select filters and JavaScript charts; the full Dash application below supports multi-select filters and Plotly charts.

## Run the Python/Dash application locally

Download the repository ZIP and extract it. Open a terminal inside the extracted project folder.

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Keep the terminal running, then open http://127.0.0.1:8050 in your browser. This is a local address, not a public website. On first run the Python application retrieves the public `clean_superstore.csv` from the earlier [Superstore repository](https://github.com/roshnicodepedia/superstore-sales-dashboard). To use a compatible local file, place it beside `app.py` or set `SUPERSTORE_CSV` to its path.

## Features

- Five dynamic KPIs: sales, profit, margin, unique orders and units.
- Region, category, segment and date filters.
- Six charts: monthly trend, category performance, regional sales, segments, sub-category profit and margin by discount band.
- Data-driven insights, ranked summary and aggregated CSV export.
- Responsive layout, empty-data handling and loss-making profit highlights.

## Technical approach

CSV ingestion and validation → Pandas preprocessing and aggregation → Plotly figures → Dash reactive callbacks. The standalone HTML edition embeds only the required, de-identified records and calculates filtered results in JavaScript.

## Test

```bash
python app.py --self-test
```

Python tests cover KPIs, regional filtering, summary totals, chart generation, empty filters and Dash HTTP routes.

## Data and limitations

Based on the public Superstore retail dataset in the author's earlier repository. Customer names, customer IDs and addresses are omitted; the browser edition replaces order IDs with internal numbers. No prediction or inference about future sales is made.
