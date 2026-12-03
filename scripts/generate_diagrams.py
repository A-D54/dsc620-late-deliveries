"""Renders docs/architecture.png and docs/schema.png from plain shapes.

Run with: python scripts/generate_diagrams.py
"""

from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as plt

DOCS = Path(__file__).resolve().parents[1] / "docs"
DPI = 100

INK = "#141416"
INK_SECONDARY = "#52514e"
SURFACE = "#fcfcfb"
BOX_FILL = "#ffffff"
BOX_LINE = "#3c3c40"
BRONZE = "#c4945c"
SILVER_C = "#949ea8"
GOLD_C = "#c4a046"
QUALITY_C = "#b05c5c"
BLUE = "#2a78d6"
ARROW = "#5a5a5e"

F_HEAD = dict(fontsize=13, fontweight="bold", color=INK, family="sans-serif")
F_BODY = dict(fontsize=11, color=INK_SECONDARY, family="sans-serif")
F_SMALL = dict(fontsize=9, color=INK_SECONDARY, family="sans-serif")
F_MONO = dict(fontsize=9, color=INK, family="monospace")


def new_canvas(w: int, h: int):
    fig = plt.figure(figsize=(w / DPI, h / DPI), dpi=DPI)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)  # inverted: y grows downward, same as the old pixel layout
    ax.axis("off")
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    return fig, ax


def box(ax, xy, outline=BOX_LINE, width=2, fill=BOX_FILL):
    x0, y0, x1, y1 = xy
    ax.add_patch(
        patches.Rectangle(
            (x0, y0), x1 - x0, y1 - y0,
            linewidth=width, edgecolor=outline, facecolor=fill, zorder=2,
        )
    )


def text_center(ax, xy, text, font, ha="center"):
    ax.text(xy[0], xy[1], text, ha=ha, va="center", zorder=3, **font)


def mono_lines(ax, xy, lines, font=F_MONO, line_height=18):
    x, y = xy
    for i, line in enumerate(lines):
        ax.text(x, y + i * line_height, line, ha="left", va="center", zorder=3, **font)


def arrow(ax, p0, p1, color=ARROW, width=2.2):
    ax.annotate(
        "", xy=p1, xytext=p0,
        arrowprops=dict(arrowstyle="-|>", color=color, lw=width, mutation_scale=16),
        zorder=1,
    )


def swatch_label(ax, xy, color, label):
    x, y = xy
    ax.add_patch(patches.Rectangle((x, y - 7), 14, 14, facecolor=color, edgecolor="none"))
    ax.text(x + 22, y, label, ha="left", va="center", **F_SMALL)


def build_architecture():
    W, H = 1500, 980
    fig, ax = new_canvas(W, H)

    text_center(ax, (W / 2, 40), "Late deliveries: architecture", dict(fontsize=22, fontweight="bold", color=INK, family="sans-serif"))
    text_center(
        ax, (W / 2, 72),
        "Sources -> raw -> staging -> silver -> gold -> dashboard  (one DuckDB file, data/warehouse.duckdb)",
        F_BODY,
    )

    # --- Row 1: sources ---------------------------------------------------
    src_y0, src_y1 = 110, 185
    sources = [
        ("Olist (Kaggle)", "relational DB, 9 CSVs", 70, 330),
        ("Nager.Date", "holidays API, no key", 360, 620),
        ("Frankfurter", "FX API, no key", 650, 910),
    ]
    src_centers = []
    for name, sub, x0, x1 in sources:
        box(ax, (x0, src_y0, x1, src_y1), outline=BLUE)
        text_center(ax, ((x0 + x1) / 2, src_y0 + 25), name, F_HEAD)
        text_center(ax, ((x0 + x1) / 2, src_y0 + 52), sub, F_SMALL)
        src_centers.append((x0 + x1) / 2)

    sched_x0, sched_x1 = 1150, 1430
    box(ax, (sched_x0, src_y0, sched_x1, src_y1), outline=INK_SECONDARY)
    text_center(ax, ((sched_x0 + sched_x1) / 2, src_y0 + 18), "GitHub Actions", F_HEAD)
    text_center(ax, ((sched_x0 + sched_x1) / 2, src_y0 + 42), "daily cron, run_pipeline.py", F_SMALL)
    text_center(ax, ((sched_x0 + sched_x1) / 2, src_y0 + 62), "caches warehouse.duckdb for the watermark", F_SMALL)

    # --- Row 2: raw_operational ---------------------------------------
    op_y0, op_y1 = 225, 300
    box(ax, (70, op_y0, 910, op_y1), outline=BRONZE, width=3)
    text_center(ax, (490, op_y0 + 22), "raw_operational  (Bronze: the store's operational DB, never edited)", F_HEAD)
    text_center(
        ax, (490, op_y0 + 50),
        "orders, order_items, products, sellers, customers, category_translation, holidays, fx_rates",
        F_SMALL,
    )
    for cx in src_centers:
        arrow(ax, (cx, src_y1), (cx, op_y0))

    # --- Row 3: raw (incremental extract) -------------------------------
    raw_y0, raw_y1 = 340, 415
    box(ax, (70, raw_y0, 480, raw_y1), outline=BRONZE, width=3)
    text_center(ax, (275, raw_y0 + 20), "raw  (orders, order_items only)", F_HEAD)
    text_center(ax, (275, raw_y0 + 46), "watermark + overlap + moving cutoff", F_SMALL)
    text_center(ax, (275, raw_y0 + 64), "src/extract/olist_incremental.py, D20", F_SMALL)
    arrow(ax, (275, op_y1), (275, raw_y0))

    pipe_x0, pipe_x1 = 1150, 1430
    box(ax, (pipe_x0, raw_y0, pipe_x1, raw_y1), outline=INK_SECONDARY)
    text_center(ax, ((pipe_x0 + pipe_x1) / 2, raw_y0 + 20), "pipeline schema", F_HEAD)
    text_center(ax, ((pipe_x0 + pipe_x1) / 2, raw_y0 + 46), "watermark, run_log", F_SMALL)
    arrow(ax, ((sched_x0 + sched_x1) / 2, src_y1 + 20), (pipe_x0 + 10, raw_y0 + 37))
    arrow(ax, (480, raw_y0 + 37), (pipe_x0, raw_y0 + 37))

    # --- Row 4: staging ---------------------------------------------------
    stg_y0, stg_y1 = 460, 530
    box(ax, (70, stg_y0, 910, stg_y1), outline=SILVER_C, width=3)
    text_center(ax, (490, stg_y0 + 20), "staging  (dbt: 1:1 per source table, rename + dedup only)", F_HEAD)
    text_center(ax, (490, stg_y0 + 46), "stg_olist__*, stg_holidays, stg_fx", F_SMALL)
    arrow(ax, (275, raw_y1), (275, stg_y0))
    arrow(ax, (700, op_y1), (700, stg_y0))

    # --- Row 5: silver -----------------------------------------------------
    slv_y0, slv_y1 = 575, 645
    box(ax, (70, slv_y0, 910, slv_y1), outline=SILVER_C, width=3)
    text_center(ax, (490, slv_y0 + 20), "silver  (dbt: conform, standardize, flag, join descriptive attrs)", F_HEAD)
    text_center(
        ax, (490, slv_y0 + 46),
        "silver_orders/products/sellers/customers, silver_holidays, silver_fx_rates, silver_seller_rolling_on_time_rate",
        F_SMALL,
    )
    arrow(ax, (490, stg_y1), (490, slv_y0))

    # --- Row 6: quality (quarantine), branching off silver -----------------
    q_x0, q_x1 = 970, 1430
    q_y0, q_y1 = 575, 645
    box(ax, (q_x0, q_y0, q_x1, q_y1), outline=QUALITY_C, width=3)
    text_center(ax, ((q_x0 + q_x1) / 2, q_y0 + 20), "quality  (quarantine, a reason per row)", F_HEAD)
    text_center(ax, ((q_x0 + q_x1) / 2, q_y0 + 46), "quarantine_orders, quarantine_order_items (D23)", F_SMALL)
    arrow(ax, (910, 610), (q_x0, 610))

    # --- Row 7: gold ---------------------------------------------------
    gold_y0, gold_y1 = 690, 790
    box(ax, (70, gold_y0, 700, gold_y1), outline=GOLD_C, width=3)
    text_center(ax, (385, gold_y0 + 22), "gold/dimensions", F_HEAD)
    text_center(ax, (385, gold_y0 + 50), "dim_date, dim_product, dim_customer,", F_SMALL)
    text_center(ax, (385, gold_y0 + 70), "dim_seller (SCD2, dbt snapshot, D21)", F_SMALL)

    box(ax, (730, gold_y0, 1430, gold_y1), outline=GOLD_C, width=3)
    text_center(ax, (1080, gold_y0 + 22), "gold/facts", F_HEAD)
    text_center(ax, (1080, gold_y0 + 50), "fact_order_item  (grain: one row per order item)", F_SMALL)
    text_center(ax, (1080, gold_y0 + 70), "excludes anything in quality.quarantine_*", F_SMALL)

    arrow(ax, (490, slv_y1), (385, gold_y0))
    arrow(ax, (700, 740), (730, 740))
    arrow(ax, ((q_x0 + q_x1) / 2, q_y1), (1080, gold_y0))

    # --- Row 8: dashboard ----------------------------------------------
    dash_y0, dash_y1 = 835, 920
    box(ax, (380, dash_y0, 1120, dash_y1), outline=BLUE, width=3)
    text_center(ax, (750, dash_y0 + 22), "dashboard/app.py  (Dash, 3 charts, 2 callbacks)", F_HEAD)
    text_center(ax, (750, dash_y0 + 50), "late rate by month / category / region x holiday", F_SMALL)
    arrow(ax, (1080, gold_y1), (900, dash_y0))
    arrow(ax, (385, gold_y1), (600, dash_y0))

    # Legend
    ly = 950
    swatch_label(ax, (90, ly), BRONZE, "raw / Bronze")
    swatch_label(ax, (260, ly), SILVER_C, "staging + silver")
    swatch_label(ax, (470, ly), GOLD_C, "gold (star schema)")
    swatch_label(ax, (670, ly), QUALITY_C, "quality (quarantine)")
    swatch_label(ax, (900, ly), BLUE, "source / serving")

    return fig


def dim_box(ax, cx, cy, w, h, title, lines, note=""):
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    box(ax, (x0, y0, x1, y1), outline=SILVER_C, width=3)
    text_center(ax, (cx, y0 + 22), title, F_HEAD)
    mono_lines(ax, (x0 + 18, y0 + 46), lines)
    if note:
        text_center(ax, (cx, y1 - 16), note, F_SMALL)
    return x0, y0, x1, y1


def build_schema():
    W, H = 1500, 770
    fig, ax = new_canvas(W, H)

    text_center(ax, (W / 2, 36), "Star schema: fact_order_item", dict(fontsize=22, fontweight="bold", color=INK, family="sans-serif"))
    text_center(ax, (W / 2, 66), "Grain: one row per order item (order_id, order_item_id)", F_SMALL)
    text_center(ax, (W / 2, 86), "unknown member '-1' / 19000101 in every dimension", F_SMALL)

    row1_cy, row1_h = 225, 210
    row2_cy, row2_h = 545, 230

    dd = dim_box(
        ax, 250, row1_cy, 420, row1_h, "dim_date",
        [
            "date_key (PK, YYYYMMDD)",
            "full_date, is_weekend",
            "is_brazil_holiday  (Nager.Date)",
            "year, quarter, month, year_month",
        ],
        "+ 19000101 unknown member",
    )
    dp = dim_box(
        ax, 250, row2_cy, 420, row2_h, "dim_product",
        [
            "product_id (PK)",
            "product_category_name_english",
            "product_weight_g / _length_cm /",
            "_height_cm / _width_cm",
        ],
        "+ '-1' unknown member",
    )
    dc = dim_box(
        ax, 1250, row1_cy, 420, row1_h, "dim_customer",
        [
            "customer_unique_id (PK)",
            "customer_zip_code_prefix",
            "customer_city, customer_state",
            "customer_region  (via seed)",
        ],
        "+ '-1' unknown member",
    )
    ds = dim_box(
        ax, 1250, row2_cy, 420, row2_h, "dim_seller  (SCD2, D21)",
        [
            "seller_key (PK, hash of seller_id +",
            "  effective_from)",
            "seller_id, seller_city, seller_state,",
            "seller_region  (via seed)",
            "on_time_tier  (Good/Average/Poor/",
            "  Unrated), effective_from/_to, is_current",
        ],
        "+ '-1' unknown member, dbt snapshot",
    )

    fx0, fy0, fx1, fy1 = 520, 330, 980, 600
    box(ax, (fx0, fy0, fx1, fy1), outline=GOLD_C, width=4)
    text_center(ax, ((fx0 + fx1) / 2, fy0 + 24), "fact_order_item", F_HEAD)
    fact_lines = [
        "order_id, order_item_id  (degenerate)",
        "purchase_date_key, estimated_date_key,",
        "delivered_date_key  -> dim_date",
        "product_id  -> dim_product",
        "customer_unique_id  -> dim_customer",
        "seller_key  -> dim_seller  (point-in-time)",
        "price, freight_value, price_usd, freight_usd",
        "delivery_days, days_late, is_late (NULL if",
        "not delivered)",
    ]
    mono_lines(ax, (fx0 + 24, fy0 + 52), fact_lines)

    arrow(ax, (dd[0] + 420, dd[1] + 150), (fx0, fy0 + 60))
    arrow(ax, (dp[0] + 420, dp[1] + 60), (fx0, fy1 - 60))
    arrow(ax, (dc[0], dc[1] + 150), (fx1, fy0 + 60))
    arrow(ax, (ds[0], ds[1] + 60), (fx1, fy1 - 60))

    note_y = 650
    ax.text(
        fx0, note_y,
        "fact joins dim_seller on seller_id AND purchase_date between effective_from and effective_to,\n"
        "not a plain equi-join, since a seller can carry more than one tier over time.",
        ha="left", va="top", **F_SMALL,
    )
    ax.text(
        fx0, note_y + 44,
        "quality.quarantine_orders / quarantine_order_items (D23) are excluded from this fact entirely,\n"
        "not just nulled out: a date that conflicts with the order's status, or a negative price/freight_value.",
        ha="left", va="top", fontsize=9, family="sans-serif", color=QUALITY_C,
    )

    return fig


def main() -> None:
    arch = build_architecture()
    arch.savefig(DOCS / "architecture.png", dpi=DPI, facecolor=SURFACE)
    print(f"Wrote {DOCS / 'architecture.png'}")

    schema = build_schema()
    schema.savefig(DOCS / "schema.png", dpi=DPI, facecolor=SURFACE)
    print(f"Wrote {DOCS / 'schema.png'}")


if __name__ == "__main__":
    main()
