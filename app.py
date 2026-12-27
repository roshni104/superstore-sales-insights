"""Superstore Insights: original interactive sales and profitability analytics."""
from __future__ import annotations

import argparse
import os
import pathlib
import urllib.request

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dcc, html, no_update

DATA_URL = "https://raw.githubusercontent.com/roshnicodepedia/superstore-sales-dashboard/main/clean_superstore.csv"
ROOT = pathlib.Path(__file__).resolve().parent
PALETTE = ["#146b5c", "#429d83", "#e2b37d", "#8394ab", "#c87464"]
INK, MUTED, GRID = "#203b37", "#637a74", "#e7efea"


def load_data() -> pd.DataFrame:
    """Read an optional local CSV or the original public project dataset."""
    override = os.getenv("SUPERSTORE_CSV")
    local = pathlib.Path(override) if override else ROOT / "clean_superstore.csv"
    if not local.is_file():
        if override:
            raise FileNotFoundError(f"SUPERSTORE_CSV does not exist: {local}")
        local = ROOT / ".cache" / "clean_superstore.csv"
        if not local.exists():
            local.parent.mkdir(exist_ok=True)
            tmp = local.with_suffix(".download")
            with urllib.request.urlopen(DATA_URL, timeout=30) as response, tmp.open("wb") as output:
                output.write(response.read())
            tmp.replace(local)
    raw = pd.read_csv(local)
    required = ["Order ID", "Order Date", "Sales", "Profit", "Quantity", "Discount", "Region", "Category", "Sub-Category", "Segment"]
    missing = sorted(set(required) - set(raw.columns))
    if missing:
        raise ValueError(f"Missing dataset columns: {missing}")
    df = raw[required].copy()  # personal identifiers are excluded from the app
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    for col in ("Sales", "Profit", "Quantity", "Discount"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=required)
    df = df[df["Sales"] >= 0].copy()
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    return df


DF = load_data()


def filtered_data(regions=None, categories=None, segments=None, start=None, end=None) -> pd.DataFrame:
    data = DF
    for col, selected in [("Region", regions), ("Category", categories), ("Segment", segments)]:
        if selected:
            data = data[data[col].isin(selected)]
    if start:
        data = data[data["Order Date"] >= pd.Timestamp(start)]
    if end:
        data = data[data["Order Date"] < pd.Timestamp(end) + pd.Timedelta(days=1)]
    return data


def metrics(data: pd.DataFrame) -> dict:
    sales = float(data["Sales"].sum())
    profit = float(data["Profit"].sum())
    return {"sales": sales, "profit": profit, "margin": profit / sales * 100 if sales else 0,
            "orders": int(data["Order ID"].nunique()), "units": int(data["Quantity"].sum())}


def money(value: float) -> str:
    return ("−" if value < 0 else "") + f"${abs(value):,.0f}"


def style_chart(fig: go.Figure, *, height=288) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height,
        margin=dict(l=12, r=15, t=20, b=12),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Arial, sans-serif", size=11, color=INK),
        legend=dict(orientation="h", y=1.08, x=0, title=None, font=dict(size=10)),
        colorway=PALETTE, hoverlabel=dict(bgcolor="white", font_color=INK, font_size=12),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False, automargin=True)
    return fig


def empty_fig() -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text="No records for these filters", x=.5, y=.5, xref="paper", yref="paper", showarrow=False, font=dict(color=MUTED, size=13))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return style_chart(fig)


def build_charts(data: pd.DataFrame) -> list[go.Figure]:
    if data.empty:
        return [empty_fig() for _ in range(6)]
    monthly = data.groupby("Month", as_index=False)[["Sales", "Profit"]].sum().sort_values("Month")
    trend = go.Figure()
    trend.add_trace(go.Scatter(x=monthly.Month, y=monthly.Sales, name="Sales", mode="lines+markers", line=dict(color=PALETTE[0], width=2.8), marker=dict(size=4)))
    trend.add_trace(go.Scatter(x=monthly.Month, y=monthly.Profit, name="Profit", mode="lines+markers", line=dict(color=PALETTE[2], width=2.5), marker=dict(size=3)))
    trend.update_yaxes(tickprefix="$", tickformat="~s")
    trend.update_xaxes(dtick="M6", tickformat="%b %Y")

    cats = data.groupby("Category", as_index=False)[["Sales", "Profit"]].sum().sort_values("Sales")
    category = go.Figure()
    category.add_trace(go.Bar(y=cats.Category, x=cats.Sales, orientation="h", name="Sales", marker_color=PALETTE[0]))
    category.add_trace(go.Bar(y=cats.Category, x=cats.Profit, orientation="h", name="Profit", marker_color=PALETTE[2]))
    category.update_layout(barmode="group")
    category.update_xaxes(tickprefix="$", tickformat="~s")

    regions = data.groupby("Region", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
    region = px.bar(regions, x="Region", y="Sales", color="Region", color_discrete_sequence=PALETTE, text_auto=".2s")
    region.update_layout(showlegend=False)
    region.update_yaxes(tickprefix="$", tickformat="~s")

    subs = data.groupby("Sub-Category", as_index=False)["Profit"].sum().sort_values("Profit")
    sub = go.Figure(go.Bar(y=subs["Sub-Category"], x=subs.Profit, orientation="h",
                           marker_color=[PALETTE[4] if p < 0 else PALETTE[1] for p in subs.Profit]))
    sub.update_xaxes(tickprefix="$", tickformat="~s")

    segments = data.groupby("Segment", as_index=False)["Sales"].sum()
    segment = go.Figure(go.Pie(labels=segments.Segment, values=segments.Sales, hole=.60,
                              marker=dict(colors=PALETTE), textinfo="percent", hovertemplate="%{label}: $%{value:,.0f}<extra></extra>"))
    segment.update_layout(annotations=[dict(text=f"{len(segments)}<br>segments", x=.5, y=.5, showarrow=False, font=dict(size=15, color=INK))])

    discount = data.copy()
    discount["Discount band"] = pd.cut(discount.Discount, bins=[-.001, .001, .1, .2, .4, 1.01],
                                          labels=["0%", "0–10%", "10–20%", "20–40%", "40%+"])
    band = discount.groupby("Discount band", observed=True)[["Sales", "Profit"]].sum().reset_index()
    band["Margin"] = band.Profit.div(band.Sales.where(band.Sales.ne(0))).fillna(0) * 100
    margin = go.Figure(go.Bar(x=band["Discount band"].astype(str), y=band.Margin,
                              marker_color=[PALETTE[4] if v < 0 else PALETTE[1] for v in band.Margin],
                              text=[f"{v:.1f}%" for v in band.Margin], textposition="outside"))
    margin.update_yaxes(ticksuffix="%")
    return [style_chart(trend), style_chart(category), style_chart(region), style_chart(segment), style_chart(sub, height=360), style_chart(margin, height=360)]


def summarize(data: pd.DataFrame) -> pd.DataFrame:
    return data.groupby(["Region", "Category", "Segment"], as_index=False).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"), Units=("Quantity", "sum"))


def render_dashboard(regions, categories, segments, start, end):
    data = filtered_data(regions, categories, segments, start, end)
    k = metrics(data)
    figs = build_charts(data)
    if data.empty:
        insight = "No transactions match the selected filters."
    else:
        best = data.groupby("Category")["Sales"].sum().idxmax()
        losses = data.groupby("Sub-Category")["Profit"].sum()
        weakest = losses.idxmin()
        label = "loss-making sub-category" if losses.loc[weakest] < 0 else "lowest-profit sub-category"
        insight = f"{best} leads sales. {weakest} is the {label} ({money(losses.loc[weakest])})."
    table = summarize(data).sort_values("Sales", ascending=False).head(8)
    rows = [html.Tr([html.Td(r.Region), html.Td(r.Category), html.Td(r.Segment), html.Td(money(r.Sales), className="number"), html.Td(money(r.Profit), className="number loss" if r.Profit < 0 else "number"), html.Td(f"{r.Orders:,}", className="number")]) for r in table.itertuples()]
    return [money(k["sales"]), money(k["profit"]), f'{k["margin"]:.1f}%', f'{k["orders"]:,}', f'{k["units"]:,}', f"{len(data):,} line items", insight, *figs, rows]


app = Dash(__name__, title="Superstore Insights")
CSS = """
:root{--bg:#f3f6f4;--paper:#fff;--ink:#203b37;--muted:#637a74;--line:#e0e9e4;--brand:#146b5c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:Inter,Arial,sans-serif}
header{background:#183a32;color:white;padding:20px 4vw;display:flex;align-items:center;justify-content:space-between;gap:12px}
.brand{font-weight:700;font-size:20px;letter-spacing:-.3px;display:flex;align-items:center;gap:10px}.brand-mark{display:inline-grid;place-items:center;background:#a1ddbf;color:#183a32;border-radius:9px;width:35px;height:35px;font-size:15px;font-weight:800}.header-label{font-size:12px;color:#c7e1d7}
.container{max-width:1530px;margin:auto;padding:27px 3.5vw 45px}.page-title{font-size:31px;margin:0 0 4px;letter-spacing:-.8px}.muted{color:var(--muted);font-size:13px}.heading{display:flex;align-items:end;justify-content:space-between;gap:12px;margin-bottom:20px}.btn{border:0;border-radius:9px;background:var(--brand);color:white;font-weight:650;font-size:13px;padding:11px 15px;cursor:pointer}
.filters{display:grid;grid-template-columns:repeat(3,minmax(0,1fr)) minmax(235px,1.4fr);gap:12px;padding:15px;background:white;border-radius:13px;border:1px solid var(--line);margin-bottom:16px}.filter-label{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.3px;margin-bottom:7px;color:var(--muted)}.DateRangePickerInput{border:1px solid #d9e3dd!important;border-radius:5px}.DateInput_input{font-size:12px!important;padding:9px!important}.DateInput{width:91px!important}.DateRangePickerInput_arrow{padding:0 3px!important}.kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:13px;margin-bottom:15px}.kpi{background:white;border:1px solid var(--line);border-radius:13px;padding:16px;box-shadow:0 5px 14px #1e3d2c07}.kpi-label{font-size:12px;color:var(--muted);margin-bottom:6px}.kpi-value{font-size:clamp(21px,2.1vw,29px);font-weight:750;letter-spacing:-.8px;white-space:nowrap}.insight{display:flex;justify-content:space-between;gap:12px;padding:11px 15px;margin-bottom:18px;background:#e5f3eb;border:1px solid #d3e9da;border-radius:11px;font-size:13px;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}.chart{background:white;border:1px solid var(--line);border-radius:13px;padding:16px 13px 8px;min-width:0}.chart h3{font-size:15px;margin:0 0 4px 6px;font-weight:700}.chart .desc{font-size:11px;color:var(--muted);margin-left:6px}.chart .js-plotly-plot{min-width:0}.table-card{background:white;border:1px solid var(--line);border-radius:13px;padding:16px;margin-top:15px;overflow:auto}.table-card h3{margin:0 0 12px;font-size:15px}table{border-collapse:collapse;width:100%;font-size:12px;white-space:nowrap}th{text-align:left;background:#f1f6f3;font-size:11px;color:var(--muted);padding:10px}td{padding:10px;border-bottom:1px solid var(--line)}.number{text-align:right;font-variant-numeric:tabular-nums}.loss{color:#a64d41}.footer{color:var(--muted);font-size:11px;margin:14px 0 0}
@media(max-width:900px){.filters{grid-template-columns:1fr 1fr}.kpis{grid-template-columns:repeat(3,minmax(0,1fr))}.container{padding:20px 3vw}.grid{grid-template-columns:1fr}}@media(max-width:520px){.filters{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.heading,.insight{align-items:start;flex-direction:column}.header-label{display:none}}
"""
app.index_string = f"""<!DOCTYPE html><html><head>{{%metas%}}<title>{{%title%}}</title>{{%favicon%}}{{%css%}}<style>{CSS}</style></head><body>{{%app_entry%}}<footer>{{%config%}}{{%scripts%}}{{%renderer%}}</footer></body></html>"""


def filt(label, id_, col):
    return html.Div([html.Div(label, className="filter-label"),
                     dcc.Dropdown(id=id_, options=[{"label": i, "value": i} for i in sorted(DF[col].unique())],
                                  multi=True, placeholder=f"All {label.lower()}s", value=[])])


def kpi(label, id_):
    return html.Div([html.Div(label, className="kpi-label"), html.Div("—", id=id_, className="kpi-value")], className="kpi")


def chart(title, desc, id_):
    return html.Div([html.H3(title), html.Div(desc, className="desc"),
                     dcc.Graph(id=id_, config={"displayModeBar": False, "responsive": True})], className="chart")


date_min = DF["Order Date"].min().date()
date_max = DF["Order Date"].max().date()
app.layout = html.Div([
    html.Header([html.Div([html.Span("SI", className="brand-mark"), "Superstore Insights"], className="brand"), html.Span("Sales & profitability analytics", className="header-label")]),
    html.Main([
        html.Div([html.Div([html.H1("Retail performance", className="page-title"), html.Div(f"Explore {date_min:%b %Y} – {date_max:%b %Y}", className="muted")]), html.Button("Export summary CSV", id="export", className="btn", n_clicks=0), dcc.Download(id="download")], className="heading"),
        html.Div([filt("Region", "region", "Region"), filt("Category", "category", "Category"), filt("Segment", "segment", "Segment"), html.Div([html.Div("Date range", className="filter-label"), dcc.DatePickerRange(id="dates", min_date_allowed=date_min, max_date_allowed=date_max, start_date=date_min, end_date=date_max, display_format="DD MMM YY", minimum_nights=0)])], className="filters"),
        html.Div([kpi("Total sales", "sales"), kpi("Total profit", "profit"), kpi("Profit margin", "margin"), kpi("Unique orders", "orders"), kpi("Units sold", "units")], className="kpis"),
        html.Div([html.Span(id="insight"), html.Span(id="count")], className="insight"),
        html.Div([
            chart("Monthly sales & profit", "Track changes over time", "trend"),
            chart("Category performance", "Sales and profit compared", "category_chart"),
            chart("Regional sales", "Contribution by region", "regional"),
            chart("Customer segments", "Share of sales by segment", "segments"),
            chart("Sub-category profitability", "Find loss-making product groups", "subcategory"),
            chart("Margin by discount band", "Profit as a share of sales", "discount"),
        ], className="grid"),
        html.Div([html.H3("Top sales groups"), html.Table([html.Thead(html.Tr([html.Th(x, className="number" if x in {"Sales","Profit","Orders"} else "") for x in ["Region", "Category", "Segment", "Sales", "Profit", "Orders"]])), html.Tbody(id="table")])], className="table-card"),
        html.P("Source: Superstore retail dataset. Aggregate outputs only; no customer names or customer IDs are exposed.", className="footer")
    ], className="container")
])


@app.callback(
    [Output(id_, "children") for id_ in ["sales", "profit", "margin", "orders", "units", "count", "insight"]]
    + [Output(id_, "figure") for id_ in ["trend", "category_chart", "regional", "segments", "subcategory", "discount"]]
    + [Output("table", "children")],
    [Input("region", "value"), Input("category", "value"), Input("segment", "value"), Input("dates", "start_date"), Input("dates", "end_date")])
def update(regions, categories, segments, start, end):
    return render_dashboard(regions, categories, segments, start, end)


@app.callback(Output("download", "data"), Input("export", "n_clicks"),
              State("region", "value"), State("category", "value"), State("segment", "value"), State("dates", "start_date"), State("dates", "end_date"), prevent_initial_call=True)
def download(n, regions, categories, segments, start, end):
    if not n:
        return no_update
    return dcc.send_data_frame(summarize(filtered_data(regions, categories, segments, start, end)).to_csv,
                               "superstore_sales_summary.csv", index=False)


def self_test():
    assert len(DF) > 0 and list(DF.columns).count("Customer Name") == 0
    k = metrics(DF)
    assert abs(k["sales"] - DF.Sales.sum()) < .001
    assert k["orders"] == DF["Order ID"].nunique()
    assert abs(summarize(DF).Sales.sum() - k["sales"]) < .001
    for region in sorted(DF.Region.unique()):
        data = filtered_data([region])
        assert len(data) > 0 and set(data.Region) == {region}
        assert len(build_charts(data)) == 6
        assert all(fig.data for fig in build_charts(data))
    assert filtered_data(["does not exist"]).empty
    assert metrics(filtered_data(["does not exist"]))["margin"] == 0
    assert len(build_charts(filtered_data(["does not exist"]))) == 6
    assert len(render_dashboard([], [], [], date_min.isoformat(), date_max.isoformat())) == 14
    with app.server.test_client() as client:
        assert client.get("/").status_code == 200
        assert client.get("/_dash-layout").status_code == 200
        assert client.get("/_dash-dependencies").status_code == 200
    print(f"Passed data, aggregation, four region, empty-result, chart and HTTP tests: {len(DF):,} rows, {k['orders']:,} orders.")
    print("Sales", money(k["sales"]), "profit", money(k["profit"]), "margin", f"{k['margin']:.2f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--port", type=int, default=8050)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        app.run(host="127.0.0.1", port=args.port, debug=False)
