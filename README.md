# Superstore Insights — Sales & Profitability Dashboard

An original sales analytics application built with Python, Pandas, Plotly and Dash. It uses the retail dataset from Roshni's earlier Superstore project, with a redesigned dashboard, new analysis workflows, and tested interactive filters.

## Run locally
```bash
python -m venv .venv
# Activate .venv on your operating system
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8050. On first run, the application retrieves the public `clean_superstore.csv` from the earlier [Superstore repository](https://github.com/roshnicodepedia/superstore-sales-dashboard). The cached file is not committed. To work offline or use a compatible file, place `clean_superstore.csv` alongside `app.py` or set the `SUPERSTORE_CSV` environment variable to its path.

## Features
- Five dynamic KPIs: sales, profit, margin, unique orders and units.
- Multi-select region, category and segment filters, plus a date range.
- Six interactive charts: monthly trend, category comparison, region, segments, sub-category profit, and margin by discount band.
- A data-driven insight and ranked summary.
- Downloadable aggregated CSV respecting selected filters. Customer names and customer IDs are not included in the dashboard or export.
- Responsive layout, empty-data handling and loss-making profit highlights.

## Technical approach
CSV ingestion and validation → date and numeric preprocessing → Pandas filtering/aggregation → Plotly figures → Dash reactive callback. The dashboard computes metrics from filtered data, including profit margin (profit / sales) and unique orders rather than line-item count.

## Test
```bash
python app.py --self-test
```
Tests cover KPI consistency, regional filtering, summary totals, chart generation, empty filters and Dash HTTP routes.

## Stack
Python, Pandas, Plotly Express and Graph Objects, Dash callbacks, HTML/CSS, data preprocessing, exploratory analysis and CSV export.

## Data and limitations
The upstream dataset is the original public Superstore dataset in the author's earlier repository. This project does not duplicate its source code. The app validates the schema, uses aggregate figures, and omits customer-identifying fields. No prediction or inference about future sales is made.
