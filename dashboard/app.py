"""Dash app: answers the late-deliveries question from the warehouse.

Three charts:
1. Late rate by purchase month.
2. Late rate by product category, sortable by rate or by volume (callback).
3. Late rate by region, holiday vs. non-holiday purchase dates, with a
   choice of seller region or customer region (callback).

Run with: python dashboard/app.py
"""

from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "warehouse.duckdb"

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
SERIES_1 = "#2a78d6"
SERIES_2 = "#d6762a"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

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


def section(title: str, body: str, children: list) -> html.Div:
    return html.Div(
        [
            html.H2(
                title, style={"color": INK, "fontSize": "17px", "margin": "0 0 4px"}
            ),
            html.P(body, style={"color": INK_SECONDARY, "margin": "0 0 16px"}),
            *children,
        ],
        style={"marginTop": "32px"},
    )


def build_layout() -> html.Div:
    monthly_df = load_late_rate_by_month()
    category_df = load_late_rate_by_category()
    region_df = load_late_rate_by_region()

    return html.Div(
        [
            html.H1(
                "Late deliveries",
                style={"color": INK, "fontSize": "24px", "margin": "0 0 4px"},
            ),
            html.P(
                "Which product categories, sellers and regions cause the most late "
                "deliveries, and do public holidays make it worse? Undelivered orders "
                "are left out of every chart below, since lateness is unknown for them.",
                style={"color": INK_SECONDARY, "margin": "0 0 8px"},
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
            dcc.Store(id="category-data-store", data=category_df.to_dict("records")),
            dcc.Store(id="region-data-store", data=region_df.to_dict("records")),
        ],
        style={
            "fontFamily": FONT,
            "backgroundColor": SURFACE,
            "maxWidth": "960px",
            "margin": "0 auto",
            "padding": "24px",
        },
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


if __name__ == "__main__":
    app.run(debug=True)
