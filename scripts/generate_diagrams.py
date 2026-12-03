"""Renders docs/architecture.png and docs/schema.png from plain shapes, since
this machine has no graphviz/matplotlib/kaleido toolchain, only Pillow.

Run with: python scripts/generate_diagrams.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DOCS = Path(__file__).resolve().parents[1] / "docs"

INK = (20, 20, 22)
INK_SECONDARY = (82, 81, 78)
SURFACE = (252, 252, 251)
BOX_FILL = (255, 255, 255)
BOX_LINE = (60, 60, 64)
BRONZE = (196, 148, 92)
SILVER_C = (148, 158, 168)
GOLD_C = (196, 160, 70)
QUALITY_C = (176, 92, 92)
BLUE = (42, 120, 214)
ARROW = (90, 90, 94)

FONT_DIR = Path("C:/Windows/Fonts")
F_TITLE = ImageFont.truetype(str(FONT_DIR / "seguisb.ttf"), 28)
F_HEAD = ImageFont.truetype(str(FONT_DIR / "seguisb.ttf"), 17)
F_BODY = ImageFont.truetype(str(FONT_DIR / "segoeui.ttf"), 14)
F_SMALL = ImageFont.truetype(str(FONT_DIR / "segoeui.ttf"), 12)
F_MONO = ImageFont.truetype(str(FONT_DIR / "consola.ttf"), 12)
F_MONO_SMALL = ImageFont.truetype(str(FONT_DIR / "consola.ttf"), 11)


def text_center(draw, xy, text, font, fill=INK):
    x, y = xy
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x - w / 2, y - h / 2 - bbox[1]), text, font=font, fill=fill)


def box(draw, xy, fill=BOX_FILL, outline=BOX_LINE, width=2, radius=10):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw, p0, p1, color=ARROW, width=3, head=9):
    draw.line([p0, p1], fill=color, width=width)
    import math

    angle = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for side in (0.5, -0.5):
        a = angle + math.pi - side
        draw.line(
            [p1, (p1[0] + head * math.cos(a), p1[1] + head * math.sin(a))],
            fill=color,
            width=width,
        )


def swatch_label(draw, xy, color, label):
    x, y = xy
    draw.rectangle([x, y, x + 14, y + 14], fill=color)
    draw.text((x + 22, y - 2), label, font=F_SMALL, fill=INK_SECONDARY)


def build_architecture() -> Image.Image:
    W, H = 1500, 980
    img = Image.new("RGB", (W, H), SURFACE)
    d = ImageDraw.Draw(img)

    text_center(d, (W / 2, 40), "Late deliveries: architecture", F_TITLE)
    text_center(
        d,
        (W / 2, 72),
        "Sources -> raw -> staging -> silver -> gold -> dashboard  (one DuckDB file, data/warehouse.duckdb)",
        F_BODY,
        INK_SECONDARY,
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
        box(d, (x0, src_y0, x1, src_y1), outline=BLUE)
        text_center(d, ((x0 + x1) / 2, src_y0 + 25), name, F_HEAD)
        text_center(d, ((x0 + x1) / 2, src_y0 + 52), sub, F_SMALL, INK_SECONDARY)
        src_centers.append((x0 + x1) / 2)

    # Scheduling box, off to the side, feeding "every run"
    sched_x0, sched_x1 = 1150, 1430
    box(d, (sched_x0, src_y0, sched_x1, src_y1), outline=INK_SECONDARY)
    text_center(d, ((sched_x0 + sched_x1) / 2, src_y0 + 18), "GitHub Actions", F_HEAD)
    text_center(
        d,
        ((sched_x0 + sched_x1) / 2, src_y0 + 42),
        "daily cron, run_pipeline.py",
        F_SMALL,
        INK_SECONDARY,
    )
    text_center(
        d,
        ((sched_x0 + sched_x1) / 2, src_y0 + 62),
        "caches warehouse.duckdb for the watermark",
        F_SMALL,
        INK_SECONDARY,
    )

    # --- Row 2: raw_operational ---------------------------------------
    op_y0, op_y1 = 225, 300
    box(d, (70, op_y0, 910, op_y1), outline=BRONZE, width=3)
    text_center(d, (490, op_y0 + 22), "raw_operational  (Bronze: the store's operational DB, never edited)", F_HEAD)
    text_center(
        d,
        (490, op_y0 + 50),
        "orders, order_items, products, sellers, customers, category_translation, holidays, fx_rates",
        F_SMALL,
        INK_SECONDARY,
    )
    for cx in src_centers:
        arrow(d, (cx, src_y1), (cx, op_y0))

    # --- Row 3: raw (incremental extract) -------------------------------
    raw_y0, raw_y1 = 340, 415
    box(d, (70, raw_y0, 480, raw_y1), outline=BRONZE, width=3)
    text_center(d, (275, raw_y0 + 20), "raw  (orders, order_items only)", F_HEAD)
    text_center(
        d, (275, raw_y0 + 46), "watermark + overlap + moving cutoff", F_SMALL, INK_SECONDARY
    )
    text_center(d, (275, raw_y0 + 64), "src/extract/olist_incremental.py, D20", F_SMALL, INK_SECONDARY)
    arrow(d, (275, op_y1), (275, raw_y0))

    # pipeline schema, alongside
    pipe_x0, pipe_x1 = 1150, 1430
    box(d, (pipe_x0, raw_y0, pipe_x1, raw_y1), outline=INK_SECONDARY)
    text_center(d, ((pipe_x0 + pipe_x1) / 2, raw_y0 + 20), "pipeline schema", F_HEAD)
    text_center(
        d, ((pipe_x0 + pipe_x1) / 2, raw_y0 + 46), "watermark, run_log", F_SMALL, INK_SECONDARY
    )
    arrow(d, ((sched_x0 + sched_x1) / 2, src_y1 + 20), (pipe_x0 + 10, raw_y0 + 37))
    arrow(d, (480, raw_y0 + 37), (pipe_x0, raw_y0 + 37))

    # --- Row 4: staging ---------------------------------------------------
    stg_y0, stg_y1 = 460, 530
    box(d, (70, stg_y0, 910, stg_y1), outline=SILVER_C, width=3)
    text_center(d, (490, stg_y0 + 20), "staging  (dbt: 1:1 per source table, rename + dedup only)", F_HEAD)
    text_center(d, (490, stg_y0 + 46), "stg_olist__*, stg_holidays, stg_fx", F_SMALL, INK_SECONDARY)
    arrow(d, (275, raw_y1), (275, stg_y0))
    arrow(d, (700, op_y1), (700, stg_y0))

    # --- Row 5: silver -----------------------------------------------------
    slv_y0, slv_y1 = 575, 645
    box(d, (70, slv_y0, 910, slv_y1), outline=SILVER_C, width=3)
    text_center(d, (490, slv_y0 + 20), "silver  (dbt: conform, standardize, flag, join descriptive attrs)", F_HEAD)
    text_center(
        d,
        (490, slv_y0 + 46),
        "silver_orders/products/sellers/customers, silver_holidays, silver_fx_rates, silver_seller_rolling_on_time_rate",
        F_SMALL,
        INK_SECONDARY,
    )
    arrow(d, (490, stg_y1), (490, slv_y0))

    # --- Row 6: quality (quarantine), branching off silver -----------------
    q_x0, q_x1 = 970, 1430
    q_y0, q_y1 = 575, 645
    box(d, (q_x0, q_y0, q_x1, q_y1), outline=QUALITY_C, width=3)
    text_center(d, ((q_x0 + q_x1) / 2, q_y0 + 20), "quality  (quarantine, a reason per row)", F_HEAD)
    text_center(
        d,
        ((q_x0 + q_x1) / 2, q_y0 + 46),
        "quarantine_orders, quarantine_order_items (D23)",
        F_SMALL,
        INK_SECONDARY,
    )
    arrow(d, (910, 610), (q_x0, 610))

    # --- Row 7: gold ---------------------------------------------------
    gold_y0, gold_y1 = 690, 790
    box(d, (70, gold_y0, 700, gold_y1), outline=GOLD_C, width=3)
    text_center(d, (385, gold_y0 + 22), "gold/dimensions", F_HEAD)
    text_center(
        d,
        (385, gold_y0 + 50),
        "dim_date, dim_product, dim_customer,",
        F_SMALL,
        INK_SECONDARY,
    )
    text_center(
        d,
        (385, gold_y0 + 70),
        "dim_seller (SCD2, dbt snapshot, D21)",
        F_SMALL,
        INK_SECONDARY,
    )

    box(d, (730, gold_y0, 1430, gold_y1), outline=GOLD_C, width=3)
    text_center(d, (1080, gold_y0 + 22), "gold/facts", F_HEAD)
    text_center(
        d,
        (1080, gold_y0 + 50),
        "fact_order_item  (grain: one row per order item)",
        F_SMALL,
        INK_SECONDARY,
    )
    text_center(
        d,
        (1080, gold_y0 + 70),
        "excludes anything in quality.quarantine_*",
        F_SMALL,
        INK_SECONDARY,
    )
    arrow(d, (490, slv_y1), (385, gold_y0))
    arrow(d, (700, 740), (730, 740))
    arrow(d, ((q_x0 + q_x1) / 2, q_y1), (1080, gold_y0))

    # --- Row 8: dashboard ----------------------------------------------
    dash_y0, dash_y1 = 835, 920
    box(d, (380, dash_y0, 1120, dash_y1), outline=BLUE, width=3)
    text_center(d, (750, dash_y0 + 22), "dashboard/app.py  (Dash, 3 charts, 2 callbacks)", F_HEAD)
    text_center(
        d,
        (750, dash_y0 + 50),
        "late rate by month / category / region x holiday",
        F_SMALL,
        INK_SECONDARY,
    )
    arrow(d, (1080, gold_y1), (900, dash_y0))
    arrow(d, (385, gold_y1), (600, dash_y0))

    # Legend
    ly = 950
    swatch_label(d, (90, ly), BRONZE, "raw / Bronze")
    swatch_label(d, (260, ly), SILVER_C, "staging + silver")
    swatch_label(d, (470, ly), GOLD_C, "gold (star schema)")
    swatch_label(d, (670, ly), QUALITY_C, "quality (quarantine)")
    swatch_label(d, (900, ly), BLUE, "source / serving")

    return img


def build_schema() -> Image.Image:
    W, H = 1500, 770
    img = Image.new("RGB", (W, H), SURFACE)
    d = ImageDraw.Draw(img)

    text_center(d, (W / 2, 36), "Star schema: fact_order_item", F_TITLE)
    text_center(
        d,
        (W / 2, 66),
        "Grain: one row per order item (order_id, order_item_id)",
        F_SMALL,
        INK_SECONDARY,
    )
    text_center(
        d,
        (W / 2, 86),
        "unknown member '-1' / 19000101 in every dimension",
        F_SMALL,
        INK_SECONDARY,
    )

    def dim_box(cx, cy, w, h, title, lines, note=""):
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        box(d, (x0, y0, x1, y1), outline=SILVER_C, width=3)
        text_center(d, (cx, y0 + 22), title, F_HEAD)
        for i, line in enumerate(lines):
            d.text((x0 + 18, y0 + 46 + i * 20), line, font=F_MONO_SMALL, fill=INK)
        if note:
            text_center(d, (cx, y1 - 16), note, F_SMALL, INK_SECONDARY)
        return x0, y0, x1, y1

    row1_cy, row1_h = 225, 210
    row2_cy, row2_h = 545, 230

    dd = dim_box(
        250, row1_cy, 420, row1_h,
        "dim_date",
        [
            "date_key (PK, YYYYMMDD)",
            "full_date, is_weekend",
            "is_brazil_holiday  (Nager.Date)",
            "year, quarter, month, year_month",
        ],
        "+ 19000101 unknown member",
    )
    dp = dim_box(
        250, row2_cy, 420, row2_h,
        "dim_product",
        [
            "product_id (PK)",
            "product_category_name_english",
            "product_weight_g / _length_cm /",
            "_height_cm / _width_cm",
        ],
        "+ '-1' unknown member",
    )
    dc = dim_box(
        1250, row1_cy, 420, row1_h,
        "dim_customer",
        [
            "customer_unique_id (PK)",
            "customer_zip_code_prefix",
            "customer_city, customer_state",
            "customer_region  (via seed)",
        ],
        "+ '-1' unknown member",
    )
    ds = dim_box(
        1250, row2_cy, 420, row2_h,
        "dim_seller  (SCD2, D21)",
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

    # --- Fact table, centered between the two dimension rows ------------
    fx0, fy0, fx1, fy1 = 520, 330, 980, 600
    box(d, (fx0, fy0, fx1, fy1), outline=GOLD_C, width=4)
    text_center(d, ((fx0 + fx1) / 2, fy0 + 24), "fact_order_item", F_HEAD)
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
    for i, line in enumerate(fact_lines):
        d.text((fx0 + 24, fy0 + 52 + i * 22), line, font=F_MONO_SMALL, fill=INK)

    arrow(d, (dd[0] + 420, dd[1] + 150), (fx0, fy0 + 60))
    arrow(d, (dp[0] + 420, dp[1] + 60), (fx0, fy1 - 60))
    arrow(d, (dc[0], dc[1] + 150), (fx1, fy0 + 60))
    arrow(d, (ds[0], ds[1] + 60), (fx1, fy1 - 60))

    # SCD2 point-in-time join note
    note_y = 650
    d.text(
        (fx0, note_y),
        "fact joins dim_seller on seller_id AND purchase_date between effective_from and effective_to,\n"
        "not a plain equi-join, since a seller can carry more than one tier over time.",
        font=F_SMALL,
        fill=INK_SECONDARY,
    )

    # Quality note
    d.text(
        (fx0, note_y + 50),
        "quality.quarantine_orders / quarantine_order_items (D23) are excluded from this fact entirely,\n"
        "not just nulled out: a date that conflicts with the order's status, or a negative price/freight_value.",
        font=F_SMALL,
        fill=QUALITY_C,
    )

    return img


def main() -> None:
    arch = build_architecture()
    arch.save(DOCS / "architecture.png")
    print(f"Wrote {DOCS / 'architecture.png'} ({arch.size[0]}x{arch.size[1]})")

    schema = build_schema()
    schema.save(DOCS / "schema.png")
    print(f"Wrote {DOCS / 'schema.png'} ({schema.size[0]}x{schema.size[1]})")


if __name__ == "__main__":
    main()
