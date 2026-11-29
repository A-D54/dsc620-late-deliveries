"""Dash app: answers the late-deliveries question from the warehouse.

First chart: late rate by purchase month. More charts and callbacks land once
the other dimensions are wired into fact_order_item.

Run with: python dashboard/app.py
"""

from pathlib import Path

import duckdb
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, dcc, html

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "warehouse.duckdb"

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
INK_MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"
SERIES_1 = "#2a78d6"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

MIN_ITEMS_PER_MONTH = 100  # the first and last months have a handful of items, which would plot as 0% or 100%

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


def build_layout() -> html.Div:
    df = load_late_rate_by_month()
    return html.Div(
        [
            html.H1(
                "Late deliveries",
                style={"color": INK, "fontSize": "24px", "margin": "0 0 4px"},
            ),
            html.P(
                "Share of delivered order items that arrived after the estimated "
                "delivery date, by purchase month. Undelivered orders are left out, and "
                f"months with fewer than {MIN_ITEMS_PER_MONTH} delivered items are only in the table.",
                style={"color": INK_SECONDARY, "margin": "0 0 16px"},
            ),
            dcc.Graph(
                id="late-rate-by-month",
                figure=late_rate_figure(
                    df[df["delivered_items"] >= MIN_ITEMS_PER_MONTH]
                ),
                config={"displayModeBar": False},
            ),
            html.Details(
                [html.Summary("Show as table"), monthly_table(df)],
                style={"color": INK_SECONDARY, "marginTop": "8px"},
            ),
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

if __name__ == "__main__":
    app.run(debug=True)
