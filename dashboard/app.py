"""Dash app: answers the late-deliveries question from the warehouse.

Four panels:
1. Late rate by purchase month.
2. Late rate by product category, sortable by rate or by volume (callback).
3. Late rate by region, holiday vs. non-holiday purchase dates, with a
   choice of seller region or customer region (callback).
4. Seller reliability over time: the History/SCD2 extension, interactive.
   Pick a seller with recorded tier changes and see their rolling on-time
   rate and on_time_tier version by version (callback).

Run with: python dashboard/app.py
"""

from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "warehouse.duckdb"

SURFACE = "#ffffff"
INK = "#15140f"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#eeede7"
BASELINE = "#d7d5cb"
SERIES_1 = "#2a78d6"
SERIES_2 = "#d6762a"
GOOD = "#2f8f5b"
AVERAGE = "#d6a72a"
POOR = "#c24b4b"
TIER_COLOR = {"Good": GOOD, "Average": AVERAGE, "Poor": POOR, "Unrated": INK_MUTED}
FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'

MIN_ITEMS_PER_MONTH = 100  # the first and last months have a handful of items, which would plot as 0% or 100%
MIN_ITEMS_PER_CATEGORY = (
    30  # same idea: a category with a handful of items is noise, not signal
)
MIN_ITEMS_PER_REGION = 30

LATE_RATE_BY_MONTH_SQL = """
    select
        d.year_month,
        count(*) filter (where f.is_late) as late_items,
        count(f.is_late) as delivered_items
    from gold.fact_order_item f
    join gold.dim_date d on d.date_key = f.purchase_date_key
    where f.is_delivered
    group by d.year_month
    order by d.year_month
"""


def load_late_rate_by_month() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        df = con.execute(LATE_RATE_BY_MONTH_SQL).df()
    finally:
        con.close()
    df["late_rate"] = df["late_items"] / df["delivered_items"]
    return df


LATE_RATE_BY_CATEGORY_SQL = """
    select
        p.product_category_name_english as category,
        count(*) filter (where f.is_late) as late_items,
        count(f.is_late) as delivered_items
    from gold.fact_order_item f
    join gold.dim_product p on p.product_id = f.product_id
    where f.is_delivered
    group by p.product_category_name_english
"""


def load_late_rate_by_category() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        df = con.execute(LATE_RATE_BY_CATEGORY_SQL).df()
    finally:
        con.close()
    df["late_rate"] = df["late_items"] / df["delivered_items"]
    return df[df["delivered_items"] >= MIN_ITEMS_PER_CATEGORY]


LATE_RATE_BY_REGION_SQL = """
    select
        s.seller_region,
        c.customer_region,
        d.is_brazil_holiday,
        f.is_late
    from gold.fact_order_item f
    join gold.dim_seller s on s.seller_key = f.seller_key
    join gold.dim_customer c on c.customer_unique_id = f.customer_unique_id
    join gold.dim_date d on d.date_key = f.purchase_date_key
    where f.is_delivered
"""


def load_late_rate_by_region() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        df = con.execute(LATE_RATE_BY_REGION_SQL).df()
    finally:
        con.close()
    return df


KPI_SQL = """
    select
        count(*) filter (where f.is_delivered) as delivered_items,
        count(*) filter (where f.is_late) as late_items,
        (select count(distinct seller_id) from gold.dim_seller where seller_id <> '-1') as sellers,
        (
            select count(*) from (
                select seller_id from gold.dim_seller_history
                group by seller_id having count(*) > 1
            )
        ) as sellers_with_history
    from gold.fact_order_item f
"""


def load_kpis() -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        row = con.execute(KPI_SQL).fetchone()
    finally:
        con.close()
    delivered, late, sellers, sellers_with_history = row
    return {
        "delivered_items": delivered,
        "late_rate": late / delivered,
        "sellers": sellers,
        "sellers_with_history": sellers_with_history,
    }


SELLER_HISTORY_SQL = """
    select
        seller_id,
        on_time_tier,
        orders_so_far,
        rolling_on_time_rate,
        row_number() over (partition by seller_id order by dbt_valid_from) as version
    from gold.dim_seller_history
    qualify count(*) over (partition by seller_id) > 1
    order by seller_id, version
"""


def load_seller_history() -> pd.DataFrame:
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        df = con.execute(SELLER_HISTORY_SQL).df()
    finally:
        con.close()
    return df


def seller_history_options(df: pd.DataFrame) -> list:
    counts = df.groupby("seller_id")["version"].max().sort_values(ascending=False)
    return [
        {"label": f"{sid[:8]}  ({n} tier versions)", "value": sid}
        for sid, n in counts.items()
    ]


def seller_history_figure(df: pd.DataFrame, seller_id: str) -> go.Figure:
    one = df[df["seller_id"] == seller_id].sort_values("version")
    colors = [TIER_COLOR.get(t, INK_MUTED) for t in one["on_time_tier"]]
    fig = go.Figure()
    fig.add_hline(y=90, line=dict(color=GOOD, width=1, dash="dot"), opacity=0.5)
    fig.add_hline(y=75, line=dict(color=AVERAGE, width=1, dash="dot"), opacity=0.5)
    fig.add_trace(
        go.Scatter(
            x=one["orders_so_far"],
            y=one["rolling_on_time_rate"] * 100,
            mode="lines+markers",
            line=dict(color=INK_MUTED, width=2),
            marker=dict(size=11, color=colors, line=dict(color=SURFACE, width=1.5)),
            customdata=one[["on_time_tier", "version"]],
            hovertemplate=(
                "Version %{customdata[1]}: <b>%{customdata[0]}</b><br>"
                "%{x:,} delivered orders so far<br>"
                "Rolling on-time rate: %{y:.1f}%"
                "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK_SECONDARY, size=13),
        margin=dict(l=56, r=24, t=16, b=48),
        showlegend=False,
        hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK)),
        xaxis=dict(
            title="Delivered orders so far (not a calendar date)",
            showgrid=False,
            linecolor=BASELINE,
            tickfont=dict(color=INK_MUTED),
        ),
        yaxis=dict(
            title="Rolling on-time rate",
            ticksuffix="%",
            range=[0, 102],
            gridcolor=GRID,
            zeroline=False,
            tickfont=dict(color=INK_MUTED),
        ),
    )
    return fig


def aggregate_region_holiday(df: pd.DataFrame, region_col: str) -> pd.DataFrame:
    grouped = (
        df.groupby([region_col, "is_brazil_holiday"])["is_late"]
        .agg(late_items="sum", delivered_items="count")
        .reset_index()
    )
    grouped["late_rate"] = grouped["late_items"] / grouped["delivered_items"]
    kept_regions = (
        grouped.groupby(region_col)["delivered_items"]
        .sum()
        .loc[lambda s: s >= MIN_ITEMS_PER_REGION]
        .index
    )
    return grouped[grouped[region_col].isin(kept_regions)]


def late_rate_figure(df: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Scatter(
            x=pd.to_datetime(df["year_month"]),
            y=df["late_rate"],
            mode="lines+markers",
            line=dict(color=SERIES_1, width=2),
            marker=dict(size=8, color=SERIES_1, line=dict(color=SURFACE, width=2)),
            customdata=df[["late_items", "delivered_items"]],
            hovertemplate=(
                "<b>%{x|%Y-%m}</b><br>"
                "Late rate: %{y:.1%}<br>"
                "%{customdata[0]:,} late of %{customdata[1]:,} delivered items"
                "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK_SECONDARY, size=13),
        margin=dict(l=56, r=24, t=16, b=48),
        showlegend=False,
        hovermode="x",
        hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK)),
        xaxis=dict(
            type="date",
            tickformat="%Y-%m",
            dtick="M1",
            tickangle=-45,
            showgrid=False,
            linecolor=BASELINE,
            tickfont=dict(color=INK_MUTED),
        ),
        yaxis=dict(
            tickformat=".0%",
            rangemode="tozero",
            gridcolor=GRID,
            zeroline=False,
            tickfont=dict(color=INK_MUTED),
        ),
    )
    return fig


def category_figure(df: pd.DataFrame, sort_by: str) -> go.Figure:
    ordered = df.sort_values(sort_by).tail(15)
    fig = go.Figure(
        go.Bar(
            x=ordered["late_rate"],
            y=ordered["category"],
            orientation="h",
            marker=dict(color=SERIES_1),
            customdata=ordered[["late_items", "delivered_items"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Late rate: %{x:.1%}<br>"
                "%{customdata[0]:,} late of %{customdata[1]:,} delivered items"
                "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK_SECONDARY, size=13),
        margin=dict(l=160, r=24, t=16, b=40),
        showlegend=False,
        hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK)),
        xaxis=dict(
            tickformat=".0%",
            rangemode="tozero",
            gridcolor=GRID,
            zeroline=False,
            tickfont=dict(color=INK_MUTED),
        ),
        yaxis=dict(showgrid=False, linecolor=BASELINE, tickfont=dict(color=INK_MUTED)),
    )
    return fig


def region_holiday_figure(df: pd.DataFrame, region_col: str) -> go.Figure:
    ordered = (
        df.groupby(region_col)["delivered_items"]
        .sum()
        .sort_values(ascending=False)
        .index
    )
    non_holiday = df[~df["is_brazil_holiday"]].set_index(region_col).reindex(ordered)
    holiday = df[df["is_brazil_holiday"]].set_index(region_col).reindex(ordered)
    fig = go.Figure(
        [
            go.Bar(
                name="Non-holiday",
                x=ordered,
                y=non_holiday["late_rate"],
                marker=dict(color=SERIES_1),
                customdata=non_holiday[["late_items", "delivered_items"]],
                hovertemplate=(
                    "<b>%{x}</b>, non-holiday<br>Late rate: %{y:.1%}<br>"
                    "%{customdata[0]:,} late of %{customdata[1]:,} delivered items<extra></extra>"
                ),
            ),
            go.Bar(
                name="Holiday",
                x=ordered,
                y=holiday["late_rate"],
                marker=dict(color=SERIES_2),
                customdata=holiday[["late_items", "delivered_items"]],
                hovertemplate=(
                    "<b>%{x}</b>, holiday<br>Late rate: %{y:.1%}<br>"
                    "%{customdata[0]:,} late of %{customdata[1]:,} delivered items<extra></extra>"
                ),
            ),
        ]
    )
    fig.update_layout(
        barmode="group",
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK_SECONDARY, size=13),
        margin=dict(l=56, r=24, t=16, b=40),
        legend=dict(orientation="h", y=1.1, x=0, font=dict(color=INK_SECONDARY)),
        hoverlabel=dict(bgcolor=SURFACE, font=dict(family=FONT, color=INK)),
        xaxis=dict(showgrid=False, linecolor=BASELINE, tickfont=dict(color=INK_MUTED)),
        yaxis=dict(
            tickformat=".0%",
            rangemode="tozero",
            gridcolor=GRID,
            zeroline=False,
            tickfont=dict(color=INK_MUTED),
        ),
    )
    return fig


def monthly_table(df: pd.DataFrame) -> html.Table:
    header = html.Tr(
        [html.Th(c) for c in ("Month", "Late items", "Delivered items", "Late rate")]
    )
    rows = [
        html.Tr(
            [
                html.Td(r.year_month),
                html.Td(f"{r.late_items:,}"),
                html.Td(f"{r.delivered_items:,}"),
                html.Td(f"{r.late_rate:.1%}"),
            ]
        )
        for r in df.itertuples()
    ]
    return html.Table(
        [html.Thead(header), html.Tbody(rows)], style={"borderSpacing": "16px 4px"}
    )


def section(title: str, body: str, children: list, tag: str | None = None) -> html.Div:
    header = []
    if tag:
        header.append(html.Span(tag, className=f"card-tag{' history' if tag == 'History extension' else ''}"))
    return html.Div(
        [
            *header,
            html.H2(title),
            html.P(body, className="card-body"),
            *children,
        ],
        className="card",
    )


def kpi_card(label: str, value: str, sub: str = "") -> html.Div:
    children = [
        html.P(label, className="kpi-label"),
        html.P(value, className="kpi-value"),
    ]
    if sub:
        children.append(html.P(sub, className="kpi-sub"))
    return html.Div(children, className="kpi-card")


def build_layout() -> html.Div:
    monthly_df = load_late_rate_by_month()
    category_df = load_late_rate_by_category()
    region_df = load_late_rate_by_region()
    history_df = load_seller_history()
    kpis = load_kpis()
    history_options = seller_history_options(history_df)
    default_seller = history_options[0]["value"]

    return html.Div(
        [
            html.Div(
                [
                    html.H1("Late deliveries"),
                    html.P(
                        "Which product categories, sellers and regions cause the "
                        "most late deliveries, and do public holidays make it "
                        "worse? Undelivered orders are left out of every chart "
                        "below, since lateness is unknown for them."
                    ),
                ],
                className="hero",
            ),
            html.Div(
                [
                    kpi_card(
                        "Delivered items",
                        f"{kpis['delivered_items']:,}",
                        "across the full order history",
                    ),
                    kpi_card(
                        "Late rate",
                        f"{kpis['late_rate']:.1%}",
                        "of delivered items arrived late",
                    ),
                    kpi_card(
                        "Sellers tracked",
                        f"{kpis['sellers']:,}",
                        "with a real on-time tier",
                    ),
                    kpi_card(
                        "Sellers with real tier history",
                        f"{kpis['sellers_with_history']:,}",
                        "caught a tier change (SCD2)",
                    ),
                ],
                className="kpi-row",
            ),
            section(
                "Late rate by purchase month",
                f"Months with fewer than {MIN_ITEMS_PER_MONTH} delivered items are "
                "only in the table below.",
                [
                    dcc.Graph(
                        id="late-rate-by-month",
                        figure=late_rate_figure(
                            monthly_df[
                                monthly_df["delivered_items"] >= MIN_ITEMS_PER_MONTH
                            ]
                        ),
                        config={"displayModeBar": False},
                    ),
                    html.Details(
                        [html.Summary("Show as table"), monthly_table(monthly_df)],
                        style={"color": INK_SECONDARY, "marginTop": "8px"},
                    ),
                ],
            ),
            section(
                "Late rate by product category",
                f"Categories with fewer than {MIN_ITEMS_PER_CATEGORY} delivered items "
                "are left out. Top 15 shown either way.",
                [
                    dcc.RadioItems(
                        id="category-sort",
                        options=[
                            {"label": "Highest late rate", "value": "late_rate"},
                            {
                                "label": "Most delivered items",
                                "value": "delivered_items",
                            },
                        ],
                        value="late_rate",
                        inline=True,
                        style={"color": INK_SECONDARY, "marginBottom": "8px"},
                    ),
                    dcc.Graph(
                        id="late-rate-by-category",
                        figure=category_figure(category_df, "late_rate"),
                        config={"displayModeBar": False},
                    ),
                ],
            ),
            section(
                "Late rate by region, holiday vs. non-holiday purchase dates",
                f"Regions with fewer than {MIN_ITEMS_PER_REGION} delivered items are "
                'left out. "Holiday" means the purchase date fell on a Brazilian '
                "public holiday (Nager.Date).",
                [
                    dcc.RadioItems(
                        id="region-dimension",
                        options=[
                            {"label": "Seller region", "value": "seller_region"},
                            {"label": "Customer region", "value": "customer_region"},
                        ],
                        value="seller_region",
                        inline=True,
                        style={"color": INK_SECONDARY, "marginBottom": "8px"},
                    ),
                    dcc.Graph(
                        id="late-rate-by-region",
                        figure=region_holiday_figure(
                            aggregate_region_holiday(region_df, "seller_region"),
                            "seller_region",
                        ),
                        config={"displayModeBar": False},
                    ),
                ],
            ),
            section(
                "Seller reliability over time",
                "Every version dbt's snapshot ever recorded for this seller's "
                "on_time_tier, in the order it was captured. The x-axis is the "
                "seller's own delivered-order count, not a calendar date, since "
                "the point-in-time join keys off orders, not wall-clock time.",
                [
                    dcc.Dropdown(
                        id="seller-history-picker",
                        options=history_options,
                        value=default_seller,
                        clearable=False,
                        style={"marginBottom": "12px", "maxWidth": "420px"},
                    ),
                    dcc.Graph(
                        id="seller-history-chart",
                        figure=seller_history_figure(history_df, default_seller),
                        config={"displayModeBar": False},
                    ),
                ],
                tag="History extension",
            ),
            dcc.Store(id="category-data-store", data=category_df.to_dict("records")),
            dcc.Store(id="region-data-store", data=region_df.to_dict("records")),
            dcc.Store(id="history-data-store", data=history_df.to_dict("records")),
        ],
        className="app-shell",
    )


app = Dash(__name__)
app.layout = build_layout


@app.callback(
    Output("late-rate-by-category", "figure"),
    Input("category-sort", "value"),
    Input("category-data-store", "data"),
)
def update_category_chart(sort_by: str, data: list) -> go.Figure:
    return category_figure(pd.DataFrame.from_records(data), sort_by)


@app.callback(
    Output("late-rate-by-region", "figure"),
    Input("region-dimension", "value"),
    Input("region-data-store", "data"),
)
def update_region_chart(region_col: str, data: list) -> go.Figure:
    df = pd.DataFrame.from_records(data)
    return region_holiday_figure(aggregate_region_holiday(df, region_col), region_col)


@app.callback(
    Output("seller-history-chart", "figure"),
    Input("seller-history-picker", "value"),
    Input("history-data-store", "data"),
)
def update_seller_history_chart(seller_id: str, data: list) -> go.Figure:
    return seller_history_figure(pd.DataFrame.from_records(data), seller_id)


if __name__ == "__main__":
    app.run(debug=True)
