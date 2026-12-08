"""Generate every number, table and chart series used by the LaTeX report.

Reads data/warehouse.duckdb (read only), the dbt manifest, docs/decisions.md,
docs/proof/idempotency_run.txt and the git history, and writes LaTeX fragments
to docs/report/generated/. The report text never hard-codes a figure that can
be computed, so a rebuilt warehouse gives a rebuilt report.

Run with: python scripts/report_data.py
"""

import json
import math
import re
import subprocess
from collections import Counter
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "warehouse.duckdb"
OUT = ROOT / "docs" / "report" / "generated"
MIN_ITEMS_MONTH = 100
MIN_ITEMS_CATEGORY = 30

con = duckdb.connect(str(DB_PATH), read_only=True)
OUT.mkdir(parents=True, exist_ok=True)


def q(sql, params=None):
    return con.execute(sql, params or []).fetchall()


def one(sql, params=None):
    return q(sql, params)[0][0]


def num(n):
    return f"{int(n):,}".replace(",", "{,}")


def pct(x, d=1):
    return f"{x:.{d}f}"


def esc(s):
    return (
        str(s)
        .replace("\\", "\\textbackslash{}")
        .replace("_", "\\_\\allowbreak{}")
        .replace("%", "\\%")
        .replace("&", "\\&")
        .replace("#", "\\#")
    )


def tt(s):
    return f"\\texttt{{{esc(s)}}}"


def write(name, text):
    # Row fragments are \input inside a tabular. A trailing row terminator in the file makes LaTeX
    # emit a phantom shaded row, so the last row is left open and the caller writes the final \\ after \input.
    bs = chr(92)
    if text.endswith(bs + bs + chr(10)):
        text = text[:-3] + "%" + chr(10)
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- statistics
def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (100 * (c - h) / d, 100 * (c + h) / d)


def two_prop_p(k1, n1, k2, n2):
    if n1 == 0 or n2 == 0:
        return float("nan")
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    if se == 0:
        return 1.0
    z = (k1 / n1 - k2 / n2) / se
    return math.erfc(abs(z) / math.sqrt(2))


def fmt_p(p):
    if p != p:
        return "n/a"
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def cmh(strata):
    """Cochran-Mantel-Haenszel test and Mantel-Haenszel odds ratio.
    strata: list of (a, b, c, d) = holiday late, holiday on-time, normal late, normal on-time."""
    num_sum = var_sum = 0.0
    or_n = or_d = 0.0
    for a, b, c, d in strata:
        n = a + b + c + d
        if n < 2 or (a + b) == 0 or (c + d) == 0:
            continue
        r1, r2, c1, c2 = a + b, c + d, a + c, b + d
        e = r1 * c1 / n
        v = r1 * r2 * c1 * c2 / (n * n * (n - 1))
        num_sum += a - e
        var_sum += v
        or_n += a * d / n
        or_d += b * c / n
    stat = num_sum**2 / var_sum if var_sum else 0.0
    p = math.erfc(math.sqrt(stat / 2)) if var_sum else 1.0
    return stat, p, (or_n / or_d if or_d else float("nan"))


M = {}  # macro name -> value

# ------------------------------------------------------------ source counts
op = {
    t: one(f"select count(*) from raw_operational.{t}")
    for t in [
        "orders",
        "order_items",
        "customers",
        "products",
        "sellers",
        "order_payments",
        "order_reviews",
        "geolocation",
        "product_category_name_translation",
        "holidays",
        "fx_rates",
    ]
}
M["OpOrders"] = num(op["orders"])
M["OpItems"] = num(op["order_items"])
M["OpCustomerRows"] = num(op["customers"])
M["OpProducts"] = num(op["products"])
M["OpSellers"] = num(op["sellers"])
M["OpPayments"] = num(op["order_payments"])
M["OpReviews"] = num(op["order_reviews"])
M["OpGeo"] = num(op["geolocation"])
M["OpTranslation"] = num(op["product_category_name_translation"])
M["OpHolidayRows"] = num(op["holidays"])
M["OpFxRows"] = num(op["fx_rates"])
M["UniqueCustomers"] = num(
    one("select count(distinct customer_unique_id) from raw_operational.customers")
)
M["RepeatCustomers"] = num(
    one(
        "select count(*) from (select customer_unique_id from raw_operational.customers "
        "group by 1 having count(*) > 1)"
    )
)
M["ConflictingCustomers"] = num(
    one(
        "select count(*) from (select customer_unique_id from raw_operational.customers "
        "group by 1 having count(distinct customer_state) > 1 or count(distinct customer_city) > 1)"
    )
)
M["OrderDateMin"], M["OrderDateMax"] = [
    str(x)
    for x in q(
        "select min(cast(order_purchase_timestamp as date)), max(cast(order_purchase_timestamp as date)) "
        "from raw_operational.orders"
    )[0]
]
M["NoCategory"] = num(
    one(
        "select count(*) from raw_operational.products where product_category_name is null"
    )
)
M["Untranslated"] = num(
    one(
        "select count(*) from raw_operational.products p where product_category_name is not null and "
        "product_category_name not in (select product_category_name from raw_operational.product_category_name_translation)"
    )
)
M["DeliveredNoDate"] = num(
    one(
        "select count(*) from raw_operational.orders where order_status='delivered' and order_delivered_customer_date is null"
    )
)
M["CanceledWithDate"] = num(
    one(
        "select count(*) from raw_operational.orders where order_status<>'delivered' and order_delivered_customer_date is not null"
    )
)
M["StatusCount"] = str(
    one("select count(distinct order_status) from raw_operational.orders")
)
M["HolidayYears"] = str(
    one("select count(distinct year(holiday_date)) from raw_operational.holidays")
)
M["HolidayDates"] = num(one("select count(*) from silver.silver_holidays"))
M["FxQuoted"] = num(
    one("select count(*) from silver.silver_fx_rates where not is_carried_forward")
)
M["FxDays"] = num(one("select count(*) from silver.silver_fx_rates"))
M["FxFilled"] = num(
    one("select count(*) from silver.silver_fx_rates where is_carried_forward")
)
M["FxQuotedInRange"] = num(
    one(
        "select count(*) from silver.silver_fx_rates where not is_carried_forward and rate_date between ? and ?",
        [M["OrderDateMin"], "2018-11-12"],
    )
)
fx_lo, fx_hi = q(
    "select min(usd_rate), max(usd_rate) from silver.silver_fx_rates where rate_date between '2016-09-04' and '2018-11-12'"
)[0]
M["FxLow"], M["FxHigh"] = f"{fx_lo:.3f}", f"{fx_hi:.3f}"
M["FxSwing"] = pct(100 * (fx_hi - fx_lo) / fx_hi, 0)

# ----------------------------------------------------------- row-count flow
raw_o = one("select count(*) from raw.orders")
raw_i = one("select count(*) from raw.order_items")
stg_o = one("select count(*) from staging.stg_olist__orders")
stg_i = one("select count(*) from staging.stg_olist__order_items")
sil_o = one("select count(*) from silver.silver_orders")
q_orders = one("select count(*) from quality.quarantine_orders")
q_items_rows = one("select count(*) from quality.quarantine_order_items")
q_items = one(
    "select count(*) from staging.stg_olist__order_items i "
    "where i.order_id in (select order_id from quality.quarantine_orders) "
    "or (i.order_id, i.order_item_id) in (select order_id, order_item_id from quality.quarantine_order_items)"
)
fact_n = one("select count(*) from gold.fact_order_item")
M.update(
    {
        "RawOrders": num(raw_o),
        "RawItems": num(raw_i),
        "StgOrders": num(stg_o),
        "StgItems": num(stg_i),
        "SilOrders": num(sil_o),
        "QuarOrders": num(q_orders),
        "QuarItemRows": num(q_items_rows),
        "QuarItems": num(q_items),
        "FactRows": num(fact_n),
    }
)
assert op["order_items"] - q_items == fact_n, "row flow does not reconcile"
M["OrdersClean"] = num(sil_o - q_orders)
M["FlowCheck"] = f"{num(op['order_items'])} - {num(q_items)} = {num(fact_n)}"
quar_reasons = q(
    "select reason, count(*) from quality.quarantine_orders group by 1 order by 2 desc"
)
date_issues = {
    r: n
    for r, n in q(
        "select coalesce(date_issue,'(none)'), count(*) from silver.silver_orders group by 1"
    )
}

# ------------------------------------------------------------- business rules
late_t = one("select count(*) from gold.fact_order_item where is_late")
late_f = one("select count(*) from gold.fact_order_item where is_late is false")
late_n = one("select count(*) from gold.fact_order_item where is_late is null")
delivered = late_t + late_f
M.update(
    {
        "Delivered": num(delivered),
        "Late": num(late_t),
        "OnTime": num(late_f),
        "LateNull": num(late_n),
        "LateRate": pct(100 * late_t / delivered, 2),
    }
)
lo, hi = wilson(late_t, delivered)
M["LateRateLo"], M["LateRateHi"] = pct(lo, 2), pct(hi, 2)
M["MedianDaysLate"] = str(
    int(one("select median(days_late) from gold.fact_order_item where is_late"))
)
M["MeanDeliveryDays"] = pct(
    one("select avg(delivery_days) from gold.fact_order_item where is_delivered"), 1
)
M["MeanDaysLate"] = pct(
    one("select avg(days_late) from gold.fact_order_item where is_late"), 1
)
M["OrdersDelivered"] = num(
    one("select count(distinct order_id) from gold.fact_order_item where is_delivered")
)
M["OrdersLate"] = num(
    one("select count(distinct order_id) from gold.fact_order_item where is_late")
)

# ---------------------------------------------------------- dimension sizes
M["DimDateRows"] = num(one("select count(*) from gold.dim_date"))
M["DimDateDays"] = num(one("select count(*) from gold.dim_date where not is_unknown"))
M["DimDateHoliday"] = num(
    one("select count(*) from gold.dim_date where is_brazil_holiday")
)
M["DimProductRows"] = num(one("select count(*) from gold.dim_product"))
M["DimCustomerRows"] = num(one("select count(*) from gold.dim_customer"))
M["DimSellerRows"] = num(one("select count(*) from gold.dim_seller"))
M["SellerVersionsMax"] = str(
    one(
        "select max(c) from (select count(*) c from gold.dim_seller where seller_id<>'-1' group by seller_id)"
    )
)
tiers = q(
    "select on_time_tier, count(*) from gold.dim_seller where is_current and seller_id<>'-1' group by 1"
)
tier_n = dict(tiers)
for t in ["Good", "Average", "Poor", "Unrated"]:
    M[f"Tier{t}"] = num(tier_n.get(t, 0))
M["RealSellers"] = num(sum(tier_n.values()))

multi_versions = one(
    "select count(*) from (select seller_id from gold.dim_seller_history "
    "group by seller_id having count(*) > 1)"
)
M["SellerMultiVersions"] = num(multi_versions)
M["SellerMultiVersionsPct"] = pct(100 * multi_versions / sum(tier_n.values()), 0)
M["SellerVersionRows"] = num(one("select count(*) from gold.dim_seller_history"))
top_seller_id, top_seller_n = q(
    "select seller_id, count(*) c from gold.dim_seller_history "
    "group by seller_id order by c desc, seller_id limit 1"
)[0]
M["TopHistorySeller"] = tt(top_seller_id[:8])
M["TopHistoryVersions"] = str(top_seller_n)
top_sequence = [
    r[0]
    for r in q(
        "select on_time_tier from gold.dim_seller_history where seller_id = ? "
        "order by dbt_valid_from",
        [top_seller_id],
    )
]
M["TopHistorySequence"] = " $\\to$ ".join(esc(t) for t in top_sequence)


# ------------------------------------------------------- joins with checks
def count_sql(sql):
    return one(f"select count(*) from ({sql})")


base_items = "select * from staging.stg_olist__order_items where (order_id, order_item_id) not in (select order_id, order_item_id from quality.quarantine_order_items)"
base_orders = "select * from silver.silver_orders where order_id not in (select order_id from quality.quarantine_orders)"
steps = []
n_items0 = count_sql("select * from staging.stg_olist__order_items")
n_items1 = count_sql(base_items)
steps.append(
    (
        "Order items, minus quarantined items",
        "--",
        n_items0,
        n_items1,
        "anti-join, rows can only drop",
    )
)
j1 = (
    f"select i.*, o.customer_id, o.order_purchase_timestamp, o.order_estimated_delivery_date, "
    f"o.order_delivered_customer_date, o.is_delivered from ({base_items}) i inner join ({base_orders}) o on o.order_id=i.order_id"
)
n_j1 = count_sql(j1)
steps.append(
    (
        "$\\bowtie$ silver orders, minus quarantined orders (inner)",
        "order\\_id",
        n_items1,
        n_j1,
        f"drops the {num(q_items)} items of quarantined orders",
    )
)
j2 = f"select j.*, c.customer_unique_id from ({j1}) j left join staging.stg_olist__customers c on c.customer_id=j.customer_id"
n_j2 = count_sql(j2)
steps.append(
    (
        "$\\bowtie$ customers, to get customer\\_unique\\_id (left)",
        "customer\\_id",
        n_j1,
        n_j2,
        "right key unique",
    )
)
j3 = f"select j.*, dp.date_key pk from ({j2}) j left join gold.dim_date dp on dp.full_date=cast(j.order_purchase_timestamp as date)"
n_j3 = count_sql(j3)
steps.append(
    (
        "$\\bowtie$ dim\\_date on purchase date (left)",
        "full\\_date",
        n_j2,
        n_j3,
        "right key unique",
    )
)
j4 = f"select j.*, de.date_key ek from ({j3}) j left join gold.dim_date de on de.full_date=cast(j.order_estimated_delivery_date as date)"
n_j4 = count_sql(j4)
steps.append(
    (
        "$\\bowtie$ dim\\_date on estimated date (left)",
        "full\\_date",
        n_j3,
        n_j4,
        "right key unique",
    )
)
j5 = f"select j.*, dd.date_key dk from ({j4}) j left join gold.dim_date dd on dd.full_date=case when j.is_delivered then cast(j.order_delivered_customer_date as date) end"
n_j5 = count_sql(j5)
steps.append(
    (
        "$\\bowtie$ dim\\_date on delivered date (left)",
        "full\\_date",
        n_j4,
        n_j5,
        "right key unique",
    )
)
j6 = f"select j.*, p.product_id pid from ({j5}) j left join gold.dim_product p on p.product_id=j.product_id"
n_j6 = count_sql(j6)
steps.append(
    ("$\\bowtie$ dim\\_product (left)", "product\\_id", n_j5, n_j6, "right key unique")
)
j7 = f"select j.*, c.customer_unique_id cid from ({j6}) j left join gold.dim_customer c on c.customer_unique_id=j.customer_unique_id"
n_j7 = count_sql(j7)
steps.append(
    (
        "$\\bowtie$ dim\\_customer (left)",
        "customer\\_unique\\_id",
        n_j6,
        n_j7,
        "right key unique",
    )
)
j8 = (
    f"select j.*, s.seller_key from ({j7}) j left join gold.dim_seller s on s.seller_id=j.seller_id "
    f"and cast(j.order_purchase_timestamp as date) >= s.effective_from "
    f"and (s.effective_to is null or cast(j.order_purchase_timestamp as date) < s.effective_to)"
)
n_j8 = count_sql(j8)
steps.append(
    (
        "$\\bowtie$ dim\\_seller, point in time (left)",
        "seller\\_id + validity range",
        n_j7,
        n_j8,
        "versions do not overlap",
    )
)
j9 = f"select j.*, f.usd_rate from ({j8}) j left join silver.silver_fx_rates f on f.rate_date=cast(j.order_purchase_timestamp as date)"
n_j9 = count_sql(j9)
steps.append(
    (
        "$\\bowtie$ silver\\_fx\\_rates, as of purchase date (left)",
        "rate\\_date",
        n_j8,
        n_j9,
        "right key unique",
    )
)
assert n_j9 == fact_n, "join chain does not reproduce the fact table"
unmatched = {
    "date": one(f"select count(*) from ({j8}) where pk is null or ek is null"),
}
fx_missing = one(f"select count(*) from ({j9}) where usd_rate is null")
unknown_seller = one("select count(*) from gold.fact_order_item where seller_id='-1'")
unknown_product = one("select count(*) from gold.fact_order_item where product_id='-1'")
unknown_customer = one(
    "select count(*) from gold.fact_order_item where customer_unique_id='-1'"
)
unknown_date = one(
    "select count(*) from gold.fact_order_item where purchase_date_key=19000101 or estimated_date_key=19000101"
)
M["UnknownSeller"], M["UnknownProduct"], M["UnknownCustomer"] = (
    num(unknown_seller),
    num(unknown_product),
    num(unknown_customer),
)
M["UnknownDate"] = num(unknown_date)
M["FxMissing"] = num(fx_missing)
rows = []
for i, (name, key, before, after, note) in enumerate(steps, 1):
    delta = after - before
    delta_cell = "0" if delta == 0 else f"$-${num(-delta)}"
    rows.append(
        f"{i} & {name} & {key} & {num(before)} & {num(after)} & {delta_cell} & {note} \\\\"
    )
JOINS_TEXT = chr(10).join(rows) + chr(10)
write("joins.tex", JOINS_TEXT)
M["JoinSteps"] = str(len(steps))

# ----------------------------------------------------------------- results
months = q(
    "select d.year_month, count(*) filter (where f.is_delivered) n, count(*) filter (where f.is_late) k "
    "from gold.fact_order_item f join gold.dim_date d on d.date_key=f.purchase_date_key "
    "where f.is_delivered group by 1 order by 1"
)
kept = [(m, n, k) for m, n, k in months if n >= MIN_ITEMS_MONTH]


def moff(ym):
    y, mo = ym.split("-")
    return (int(y) - 2016) * 12 + int(mo) - 10


# x is the real month offset, so a gap in the data shows as a gap; a (x,nan) point breaks the line
_pts = []
for i, (m, n, k) in enumerate(kept):
    _pts.append(f"({moff(m)},{100 * k / n:.2f})")
    if i + 1 < len(kept) and moff(kept[i + 1][0]) - moff(m) > 1:
        _pts.append(f"({moff(m) + 1},nan)")
coords = " ".join(_pts)
_last = moff(kept[-1][0])
labels = ",".join(
    f"{2016 + (o + 9) // 12}-{(o + 9) % 12 + 1:02d}" for o in range(0, _last + 1)
)
write(
    "monthly.tex",
    f"\\def\\MonthCoords{{{coords}}}\n\\def\\MonthLabels{{{labels}}}\n\\def\\MonthLast{{{_last}}}\n",
)
worst = max(kept, key=lambda r: r[2] / r[1])
best = min(kept, key=lambda r: r[2] / r[1])
M["WorstMonth"], M["WorstMonthRate"], M["WorstMonthN"] = (
    worst[0],
    pct(100 * worst[2] / worst[1]),
    num(worst[1]),
)
M["BestMonth"], M["BestMonthRate"] = best[0], pct(100 * best[2] / best[1])
M["MonthsShown"] = str(len(kept))
M["MonthsHidden"] = str(len(months) - len(kept))
_jan = next((m for m in kept if m[0] == "2018-01"), None)
M["JanRate"] = pct(100 * _jan[2] / _jan[1]) if _jan else "n/a"
M["JanItems"] = num(_jan[1]) if _jan else "n/a"
M["PreSpikeMax"] = pct(max(100 * k / n for m, n, k in kept if m < "2017-11"))
M["PreSpikeMin"] = pct(min(100 * k / n for m, n, k in kept if m < "2017-11"))
m2018 = [(m, n, k) for m, n, k in kept if m in ("2018-02", "2018-03")]
M["SeptDelivered"] = str(next((n for m, n, k in months if m == "2016-09"), 0))

hm = q(
    "select d.year_month, d.is_brazil_holiday h, count(*) n, count(*) filter (where f.is_late) k "
    "from gold.fact_order_item f join gold.dim_date d on d.date_key=f.purchase_date_key "
    "where f.is_delivered group by 1,2"
)
hm = {(r[0], r[1]): (r[2], r[3]) for r in hm}
pts = []
for i, (m, n, k) in enumerate(kept):
    nh, kh = hm.get((m, True), (0, 0))
    if nh >= 30:
        lo, hi = wilson(kh, nh)
        r = 100 * kh / nh
        pts.append(f"({moff(m)},{r:.2f}) +- (0,{r - lo:.2f})")
OVERLAY_TEXT = chr(92) + "def" + chr(92) + "HolOverlay{" + " ".join(pts) + "}" + chr(10)
write("holiday_overlay.tex", OVERLAY_TEXT)
M["OverlayPoints"] = str(len(pts))

cats = q(
    "select p.product_category_name_english, count(*) n, count(*) filter (where f.is_late) k "
    "from gold.fact_order_item f join gold.dim_product p on p.product_id=f.product_id "
    "where f.is_delivered group by 1"
)
cats = [(c, n, k) for c, n, k in cats if n >= MIN_ITEMS_CATEGORY]
M["CategoriesShown"] = str(len(cats))
M["CategoriesTotal"] = str(
    one(
        "select count(distinct product_category_name_english) from gold.dim_product where product_id<>'-1'"
    )
)
by_rate = sorted(cats, key=lambda r: -r[2] / r[1])
by_count = sorted(cats, key=lambda r: -r[2])


def cat_rows(rs, with_share):
    out = []
    for c, n, k in rs:
        lo, hi = wilson(k, n)
        extra = f" & {pct(100 * k / late_t)}" if with_share else ""
        out.append(
            f"{tt(c)} & {num(n)} & {num(k)} & {pct(100 * k / n)} & [{pct(lo)}, {pct(hi)}]{extra} \\\\"
        )
    return "\n".join(out) + "\n"


write("cat_by_rate.tex", cat_rows(by_rate[:6], False))
write("cat_by_count.tex", cat_rows(by_count[:8], True))
top8_share = sum(k for _, _, k in by_count[:8]) / late_t
M["TopEightCatShare"] = pct(100 * top8_share, 0)
bars = " ".join(
    f"({100 * k / n:.2f},{esc(c).replace(chr(92) + '_' + chr(92) + 'allowbreak{}', ' ')})"
    for c, n, k in by_rate[:8]
)
write(
    "cat_bars.tex",
    "\\def\\CatBarCoords{"
    + " ".join(
        f"({100 * k / n:.2f},{i})" for i, (c, n, k) in enumerate(reversed(by_rate[:8]))
    )
    + "}\n"
    + "\\def\\CatBarLabels{"
    + ",".join(c.replace("_", " ") for c, n, k in reversed(by_rate[:8]))
    + "}\n",
)
M["CatTopName"], M["CatTopRate"] = (
    by_rate[0][0].replace("_", " "),
    pct(100 * by_rate[0][2] / by_rate[0][1]),
)
M["CatTopN"] = num(by_rate[0][1])
M["CatCountTop"] = by_count[0][0].replace("_", " ")
M["CatCountTopShare"] = pct(100 * by_count[0][2] / late_t)
M["CatCountTopRate"] = pct(100 * by_count[0][2] / by_count[0][1])
M["MedianCatRate"] = pct(sorted(100 * k / n for _, n, k in cats)[len(cats) // 2])


def region_table(dim, col):
    rs = q(
        f"select x.{col} reg, d.is_brazil_holiday h, count(*) n, count(*) filter (where f.is_late) k "
        f"from gold.fact_order_item f join gold.dim_date d on d.date_key=f.purchase_date_key "
        f"join gold.{dim} x on x.{'seller_key' if dim == 'dim_seller' else 'customer_unique_id'}=f.{'seller_key' if dim == 'dim_seller' else 'customer_unique_id'} "
        f"where f.is_delivered and x.{col} is not null group by 1,2"
    )
    regs = sorted({r[0] for r in rs})
    data = {(r[0], r[1]): (r[2], r[3]) for r in rs}
    return regs, data


def region_rows(regs, data):
    out, bars = [], []
    for r in regs:
        nn, kn = data.get((r, False), (0, 0))
        nh, kh = data.get((r, True), (0, 0))
        if nn + nh == 0:
            continue
        lo_n, hi_n = wilson(kn, nn)
        lo_h, hi_h = wilson(kh, nh)
        p = two_prop_p(kh, nh, kn, nn)
        rate_n = 100 * kn / nn if nn else float("nan")
        rate_h = 100 * kh / nh if nh else float("nan")
        small = "\\textsuperscript{$\\dagger$}" if nh < 100 else ""
        h_cell = f"{pct(rate_h)} [{pct(lo_h)}, {pct(hi_h)}]" if nh else "--"
        out.append(
            f"{esc(r)} & {num(nn)} & {pct(rate_n)} [{pct(lo_n)}, {pct(hi_n)}] & {num(nh)}{small} & {h_cell} & {fmt_p(p) if nh else '--'} \\\\"
        )
        bars.append((r, rate_n, rate_h, nh, lo_h, hi_h))
    return "\n".join(out) + "\n", bars


regs, data = region_table("dim_seller", "seller_region")
rows_s, bars_s = region_rows(regs, data)
write("region_seller.tex", rows_s)
_sr = {}
for _r in regs:
    _n = sum(data.get((_r, h), (0, 0))[0] for h in (True, False))
    _k = sum(data.get((_r, h), (0, 0))[1] for h in (True, False))
    if _n >= 1000:
        _sr[_r] = 100 * _k / _n
M["SellRegLow"], M["SellRegHigh"] = pct(min(_sr.values())), pct(max(_sr.values()))
regs_c, data_c = region_table("dim_customer", "customer_region")
rows_c, bars_c = region_rows(regs_c, data_c)
write("region_customer.tex", rows_c)

# customer-region lateness (descriptive, no holiday split) and delivery time
cust_rows = q(
    "select c.customer_region, count(*) n, count(*) filter (where f.is_late) k, avg(f.delivery_days) dd "
    "from gold.fact_order_item f join gold.dim_customer c on c.customer_unique_id=f.customer_unique_id "
    "where f.is_delivered and c.customer_region is not null group by 1"
)
cust_rows.sort(key=lambda r: -r[2] / r[1])
lines = []
for r, n, k, dd in cust_rows:
    lo, hi = wilson(k, n)
    lines.append(
        f"{esc(r)} & {num(n)} & {num(k)} & {pct(100 * k / n)} [{pct(lo)}, {pct(hi)}] & {dd:.1f} \\\\"
    )
write("region_cust_overall.tex", "\n".join(lines) + "\n")
_cb = sorted(cust_rows, key=lambda r: r[2] / r[1])
_cb_pts = []
_cb_pts_h = []
for i, (r, n, k, dd) in enumerate(_cb):
    lo, hi = wilson(k, n)
    p = 100 * k / n
    _cb_pts.append(f"({i},{p:.4f}) += (0,{hi - p:.4f}) -= (0,{p - lo:.4f})")
    _cb_pts_h.append(f"({p:.4f},{i}) += ({hi - p:.4f},0) -= ({p - lo:.4f},0)")
write(
    "cust_region_bars.tex",
    "\\def\\CustRegNames{"
    + ",".join(r for r, *_ in _cb)
    + "}\n"
    + "\\def\\CustRegCoords{"
    + " ".join(_cb_pts)
    + "}\n"
    + "\\def\\CustRegCoordsH{"
    + " ".join(_cb_pts_h)
    + "}\n"
    + "\\def\\CustRegDays{"
    + " ".join(f"({i},{dd:.1f})" for i, (_, _, _, dd) in enumerate(_cb))
    + "}\n"
    + "\\def\\CustRegLast{"
    + str(len(_cb) - 1)
    + "}\n",
)
M["CustTopRegion"], M["CustTopRate"] = (
    cust_rows[0][0],
    pct(100 * cust_rows[0][2] / cust_rows[0][1]),
)
M["CustTopDays"] = pct(cust_rows[0][3])
low_cust = min(cust_rows, key=lambda r: r[2] / r[1])
M["CustLowRegion"], M["CustLowRate"] = low_cust[0], pct(100 * low_cust[2] / low_cust[1])
M["CustLowDays"] = pct(low_cust[3])
M["CustTopRatio"] = pct(
    (cust_rows[0][2] / cust_rows[0][1]) / (low_cust[2] / low_cust[1]), 1
)

same = q(
    "select (s.seller_region = c.customer_region) same, count(*) n, count(*) filter (where f.is_late) k, avg(f.delivery_days) "
    "from gold.fact_order_item f join gold.dim_seller s on s.seller_key=f.seller_key "
    "join gold.dim_customer c on c.customer_unique_id=f.customer_unique_id where f.is_delivered and s.seller_region is not null "
    "and c.customer_region is not null group by 1"
)
same = {r[0]: r for r in same}
M["SameRegionShare"] = pct(100 * same[True][1] / (same[True][1] + same[False][1]), 0)
M["SameRegionRate"] = pct(100 * same[True][2] / same[True][1])
M["CrossRegionRate"] = pct(100 * same[False][2] / same[False][1])
M["SameRegionDays"], M["CrossRegionDays"] = pct(same[True][3]), pct(same[False][3])

# holiday tests at order level
ord_rows = q(
    "select d.year_month, d.is_brazil_holiday h, count(*) n, count(*) filter (where o.is_late) k from "
    "(select order_id, any_value(purchase_date_key) pk, any_value(is_late) is_late from gold.fact_order_item "
    "where is_delivered group by order_id) o join gold.dim_date d on d.date_key=o.pk group by 1,2"
)
tot = {True: [0, 0], False: [0, 0]}
strata = {}
for ym, h, n, k in ord_rows:
    tot[h][0] += n
    tot[h][1] += k
    strata.setdefault(ym, {})[h] = (n, k)
nh, kh = tot[True]
nn, kn = tot[False]
M["HolOrders"], M["HolLate"] = num(nh), num(kh)
M["NormOrders"], M["NormLate"] = num(nn), num(kn)
M["HolRate"], M["NormRate"] = pct(100 * kh / nh, 2), pct(100 * kn / nn, 2)
lo, hi = wilson(kh, nh)
M["HolLo"], M["HolHi"] = pct(lo, 1), pct(hi, 1)
lo, hi = wilson(kn, nn)
M["NormLo"], M["NormHi"] = pct(lo, 1), pct(hi, 1)
M["HolP"] = fmt_p(two_prop_p(kh, nh, kn, nn))
cm_strata = []
for ym, dct in strata.items():
    if (
        True in dct
        and False in dct
        and ym not in [m for m, n, k in months if n < MIN_ITEMS_MONTH]
    ):
        (n1, k1), (n0, k0) = dct[True], dct[False]
        cm_strata.append((k1, n1 - k1, k0, n0 - k0))
stat, p_cmh, or_mh = cmh(cm_strata)
M["CmhStrata"] = str(len(cm_strata))
M["CmhP"] = fmt_p(p_cmh)
M["CmhOR"] = f"{or_mh:.2f}"
M["CmhStat"] = f"{stat:.2f}"
# holiday on the promised delivery date
est = q(
    "select d.is_brazil_holiday h, count(*) n, count(*) filter (where o.is_late) k from "
    "(select order_id, any_value(estimated_date_key) ek, any_value(is_late) is_late from gold.fact_order_item "
    "where is_delivered group by order_id) o join gold.dim_date d on d.date_key=o.ek group by 1"
)
est = {r[0]: (r[1], r[2]) for r in est}
M["EstHolOrders"], M["EstHolRate"] = (
    num(est[True][0]),
    pct(100 * est[True][1] / est[True][0]),
)
M["EstNormRate"] = pct(100 * est[False][1] / est[False][0])
M["EstHolP"] = fmt_p(
    two_prop_p(est[True][1], est[True][0], est[False][1], est[False][0])
)

# region bars for pgfplots (seller region, holiday vs normal), regions with >=100 holiday items
keep = [b for b in bars_s if b[3] >= 100]
write(
    "region_bars.tex",
    "\\def\\RegNames{"
    + ",".join(esc(b[0]).replace("\\_\\allowbreak{}", " ") for b in keep)
    + "}\n"
    + "\\def\\RegNormal{"
    + " ".join(f"({i},{b[1]:.2f})" for i, b in enumerate(keep))
    + "}\n"
    + "\\def\\RegHoliday{"
    + " ".join(f"({i},{b[2]:.2f}) +- (0,{b[2] - b[4]:.2f})" for i, b in enumerate(keep))
    + "}\n",
)
M["HolRegionsKept"] = str(len(keep))

# ---------------------------------------------------------------- sellers
sell = q(
    "select f.seller_id, any_value(s.seller_state) st, any_value(s.seller_region) rg, count(*) n, count(*) filter (where f.is_late) k "
    "from gold.fact_order_item f join gold.dim_seller s on s.seller_key=f.seller_key "
    "where f.is_delivered and f.seller_id<>'-1' group by 1"
)
sell.sort(key=lambda r: -r[4])
n_sellers = len(sell)
M["SellersDelivered"] = num(n_sellers)
M["SellersWithLate"] = num(sum(1 for r in sell if r[4] > 0))
M["SellersNoLate"] = num(sum(1 for r in sell if r[4] == 0))
cum = 0
targets = {10: None, 50: None, 100: None}
for i, r in enumerate(sell, 1):
    cum += r[4]
    if i in targets:
        targets[i] = 100 * cum / late_t
for t, v in targets.items():
    M["TopSellers" + {10: "Ten", 50: "Fifty", 100: "Hundred"}[t]] = pct(v, 0)
top_pct = max(1, int(round(n_sellers * 0.05)))
M["TopFivePctSellers"] = num(top_pct)
M["TopFivePctShare"] = pct(100 * sum(r[4] for r in sell[:top_pct]) / late_t, 0)
M["TopFivePctItemShare"] = pct(100 * sum(r[3] for r in sell[:top_pct]) / delivered, 0)
lines = []
for rank, (sid, st, rg, n, k) in enumerate(sell[:10], 1):
    lo, hi = wilson(k, n)
    lines.append(
        f"{rank} & {tt(sid[:8])} & {esc(st)} & {num(n)} & {num(k)} & {pct(100 * k / n)} [{pct(lo)}, {pct(hi)}] & {pct(100 * k / late_t)} \\\\"
    )
write("sellers_top.tex", "\n".join(lines) + "\n")
M["TopSellerRate"] = pct(100 * sell[0][4] / sell[0][3], 0)
M["TopSellerShare"] = pct(100 * sell[0][4] / late_t, 1)
M["TopTenState"] = (
    "S\\~ao Paulo" if all(r[1] == "SP" for r in sell[:10]) else "several states"
)
M["TopSellerTenShare"] = pct(targets[10], 1)
# tiers
tier_rows = q(
    "select s.on_time_tier, count(distinct f.seller_id) sellers, count(*) n, count(*) filter (where f.is_late) k "
    "from gold.fact_order_item f join gold.dim_seller s on s.seller_key=f.seller_key "
    "where f.is_delivered and f.seller_id<>'-1' group by 1"
)
order = {"Good": 0, "Average": 1, "Poor": 2}
tier_rows.sort(key=lambda r: order.get(r[0], 9))
lines = []
for t, s, n, k in tier_rows:
    lines.append(
        f"{esc(t)} & {num(s)} & {num(n)} & {num(k)} & {pct(100 * k / n)} & {pct(100 * k / late_t)} \\\\"
    )
    if t in order:
        M[f"Tier{t}Rate"] = pct(100 * k / n, 1)
write("tiers.tex", "\n".join(lines) + "\n")
write(
    "tiers_short.tex",
    "\n".join(
        f"{esc(t)} & {num(s)} & {num(n)} & {pct(100 * k / n)} & {pct(100 * k / late_t)} \\\\"
        for t, s, n, k in tier_rows
    )
    + "\n",
)
poor = next(r for r in tier_rows if r[0] == "Poor")
M["PoorItemShare"] = pct(100 * poor[2] / delivered)
M["PoorLateShare"] = pct(100 * poor[3] / late_t)
M["PoorSellerShare"] = pct(100 * poor[1] / n_sellers)
small_tier = q(
    "select on_time_tier, count(*) filter (where orders_so_far < 10) small, count(*) from gold.int_seller_on_time_tier group by 1"
)
st = {r[0]: (r[1], r[2]) for r in small_tier}
M["PoorSmall"], M["PoorAll"] = num(st["Poor"][0]), num(st["Poor"][1])
M["PoorSmallPct"] = pct(100 * st["Poor"][0] / st["Poor"][1], 0)

# ------------------------------------------------------------------ run log
rl = q(
    "select run_id, status, cutoff_date, rows_extracted, rows_loaded, rows_quarantined, "
    "date_diff('second', started_at, finished_at) from pipeline.run_log order by started_at desc limit 8"
)
lines = []
for rid, status, cutoff, ex, ld, qu, secs in rl:
    lines.append(
        f"{tt(rid)} & {esc(status)} & {cutoff if cutoff else '--'} & {num(ex)} & {num(ld)} & {num(qu)} & {secs} \\\\"
    )
write("runlog.tex", "\n".join(lines) + "\n")
M["RunLogRows"] = str(one("select count(*) from pipeline.run_log"))

# ------------------------------------------------------------------ tests
manifest = json.loads(
    (ROOT / "dbt" / "target" / "manifest.json").read_text(encoding="utf-8")
)
nodes = manifest["nodes"]
tests = [v for v in nodes.values() if v["resource_type"] == "test"]
kinds = Counter()
test_rows = []
layer_of = lambda path: path.replace("\\", "/").split("/")[0] if path else "?"
by_layer = Counter()
for t in tests:
    tm = t.get("test_metadata")
    kind = tm["name"] if tm else "singular"
    sev = t.get("config", {}).get("severity", "error").lower()
    kinds[kind] += 1
    deps = [
        d
        for d in t["depends_on"]["nodes"]
        if d.startswith(("model.", "seed.", "snapshot."))
    ]
    model = nodes[deps[0]]["name"] if deps else "-"
    layer = layer_of(nodes[deps[0]]["path"]) if deps else "?"
    by_layer[layer] += 1
    col = t.get("column_name") or (t["name"] if not tm else "")
    test_rows.append((layer, model, kind, col, sev, t["name"]))
M["TestsTotal"] = str(len(tests))
M["TestsWarn"] = str(sum(1 for r in test_rows if r[4] == "warn"))
M["TestsStop"] = str(len(tests) - int(M["TestsWarn"]))
for k in [
    "unique",
    "not_null",
    "accepted_values",
    "relationships",
    "non_negative",
    "singular",
]:
    M["Tests" + "".join(w.capitalize() for w in k.split("_"))] = str(kinds[k])
layer_order = ["staging", "silver", "gold", "quality"]
M["TestsStaging"], M["TestsSilver"], M["TestsGold"], M["TestsQuality"] = (
    str(by_layer[l]) for l in layer_order
)
models = [v for v in nodes.values() if v["resource_type"] == "model"]
M["ModelsTotal"] = str(len(models))
M["ModelsStaging"] = str(sum(1 for m in models if layer_of(m["path"]) == "staging"))
M["ModelsSilver"] = str(sum(1 for m in models if layer_of(m["path"]) == "silver"))
M["ModelsGold"] = str(sum(1 for m in models if layer_of(m["path"]) == "gold"))
M["ModelsQuality"] = str(sum(1 for m in models if layer_of(m["path"]) == "quality"))
M["SeedsTotal"] = str(sum(1 for v in nodes.values() if v["resource_type"] == "seed"))
M["SnapshotsTotal"] = str(
    sum(1 for v in nodes.values() if v["resource_type"] == "snapshot")
)
# the 97-line inventory for the appendix
test_rows.sort(
    key=lambda r: (
        layer_order.index(r[0]) if r[0] in layer_order else 9,
        r[1],
        r[2],
        r[3],
    )
)
lines = [
    f"{esc(l)} & {tt(m)} & {esc(k)} & {tt(c) if c else '--'} & {'stop' if s == 'error' else esc(s)} \\\\"
    for l, m, k, c, s, _ in test_rows
]
write("tests_full.tex", "\n".join(lines) + "\n")
singular = [r for r in test_rows if r[2] == "singular"]

# row count of every dbt model, seed and snapshot (macros Rows<CamelName> + appendix table)
model_lines = []
for v in sorted(
    (n for n in nodes.values() if n["resource_type"] in ("model", "seed", "snapshot")),
    key=lambda n: (
        (layer_order + ["seeds", "snapshots"]).index(layer_of(n["path"]))
        if layer_of(n["path"]) in layer_order + ["seeds", "snapshots"]
        else 9,
        n["name"],
    ),
):
    try:
        rows_n = one(
            f"select count(*) from {v['schema']}.{v['alias'] if v.get('alias') else v['name']}"
        )
    except duckdb.Error:
        continue
    camel = "".join(w.capitalize() for w in re.split(r"_+", v["name"]))
    M["Rows" + camel] = num(rows_n)
    mat = v["config"].get("materialized", v["resource_type"])
    model_lines.append(
        f"{esc(v['schema'])} & {tt(v['name'])} & {esc(mat)} & {num(rows_n)} \\\\"
    )
write("model_rows.tex", "\n".join(model_lines) + "\n")

# pytest inventory
py_tests = []
for f in sorted((ROOT / "tests").glob("test_*.py")):
    for name in re.findall(
        r"^def (test_\w+)", f.read_text(encoding="utf-8"), flags=re.M
    ):
        py_tests.append((f.name, name))
M["PytestTotal"] = str(len(py_tests))
M["PytestFiles"] = str(len({f for f, _ in py_tests}))
lines = [f"{tt(f)} & {tt(n)} \\\\" for f, n in py_tests]
write("pytests.tex", "\n".join(lines) + "\n")

# ------------------------------------------------------------- idempotency
proof = (ROOT / "docs" / "proof" / "idempotency_run.txt").read_text(encoding="utf-8")
lines, same_all = [], True
for m in re.finditer(
    r"^(\S+\.\S+)\s+([\d,]+)\s+([\d,]+)\s+(yes|no)\s*$", proof, flags=re.M
):
    tbl, r1, r2, ok = m.groups()
    same_all &= ok == "yes"
    lines.append(
        f"{tt(tbl)} & {r1.replace(',', '{,}')} & {r2.replace(',', '{,}')} & {ok} \\\\"
    )
write("idempotency.tex", "\n".join(lines) + "\n")
_half = (len(lines) + 1) // 2
write("idempotency_a.tex", "\n".join(lines[:_half]) + "\n")
write("idempotency_b.tex", "\n".join(lines[_half:]) + "\n")
M["IdemTables"] = str(len(lines))
M["IdemVerdict"] = (
    "IDEMPOTENT"
    if ("IDEMPOTENT" in proof and "NOT IDEMPOTENT" not in proof and same_all)
    else "NOT IDEMPOTENT"
)

# --------------------------------------------------------------- decisions
dec = (ROOT / "docs" / "decisions.md").read_text(encoding="utf-8")
lines = []
for m in re.finditer(
    r"^## (D\d+)\. (.+)\nDate: ([^|\n]+)\|? ?(?:Status: ([^|\n]+))?", dec, flags=re.M
):
    did, title, date, status = m.groups()
    lines.append(
        (
            int(did[1:]),
            f"{did} & {esc(title.strip())} & {esc(date.strip().replace(chr(45) + chr(95) + chr(95), chr(32)).strip())} \\\\",
        )
    )
lines.sort()
write("decisions.tex", "\n".join(l for _, l in lines) + "\n")
M["DecisionsTotal"] = str(len(lines))

# -------------------------------------------------------------------- git
log = subprocess.run(
    ["git", "log", "--format=%an"], cwd=ROOT, capture_output=True, text=True
).stdout.split("\n")
c = Counter(x for x in log if x)
merge_log = subprocess.run(
    ["git", "log", "--merges", "--format=%an"], cwd=ROOT, capture_output=True, text=True
).stdout.split("\n")
mc = Counter(x for x in merge_log if x)
M["CommitsChrist"] = str(c.get("Christ TRAD", 0))
M["CommitsAdam"] = str(c.get("Adam Dandan", 0))
M["MergesOwner"] = str(mc.get("A-D", 0))
M["CommitsTotal"] = str(sum(c.values()))

# ------------------------------------------------------- environment versions
import sys
from importlib import metadata

M["VerPython"] = ".".join(map(str, sys.version_info[:3]))
for _pkg, _key in [
    ("dbt-core", "VerDbtCore"),
    ("dbt-duckdb", "VerDbtDuckdb"),
    ("duckdb", "VerDuckdb"),
    ("pandas", "VerPandas"),
    ("dash", "VerDash"),
    ("plotly", "VerPlotly"),
    ("requests", "VerRequests"),
    ("pytest", "VerPytest"),
]:
    try:
        M[_key] = metadata.version(_pkg)
    except metadata.PackageNotFoundError:
        M[_key] = "n/a"

# ------------------------------------------------------------- dbt lineage DAG
parents = manifest["parent_map"]
lin = {}
for uid, v in nodes.items():
    if v["resource_type"] in ("model", "seed", "snapshot"):
        lin[uid] = {
            "name": v["name"],
            "kind": v["resource_type"],
            "layer": layer_of(v["path"]),
        }
for uid in list(lin):
    for p in parents.get(uid, []):
        if p.startswith("source.") and p not in lin:
            s = manifest["sources"][p]
            lin[p] = {
                "name": f"{s['source_name']}.{s['name']}",
                "kind": "source",
                "layer": "source",
            }
depth = {}


def _depth(uid):
    if uid not in depth:
        ps = [p for p in parents.get(uid, []) if p in lin]
        depth[uid] = (
            0
            if (lin[uid]["kind"] == "source" or not ps)
            else 1 + max(_depth(p) for p in ps)
        )
    return depth[uid]


for uid in lin:
    _depth(uid)
maxd = max(depth.values())
xstep = 16.3 / maxd
rank = {
    "source": 0,
    "seeds": 1,
    "staging": 2,
    "silver": 3,
    "quality": 4,
    "snapshots": 5,
    "gold": 6,
}
cols = {}
for uid in lin:
    cols.setdefault(depth[uid], []).append(uid)
colour = {
    "source": "ink",
    "seed": "bronze",
    "staging": "silverc",
    "silver": "silverc",
    "quality": "qred",
    "snapshot": "goldc",
    "gold": "goldc",
}
tex = [chr(92) + "begin{tikzpicture}[x=1cm,y=1cm]"]
idx = {}
height = max(len(v) for v in cols.values())
for d, uids in sorted(cols.items()):
    uids.sort(key=lambda u: (rank.get(lin[u]["layer"], 9), lin[u]["name"]))
    top = (len(uids) - 1) / 2 * 1.05
    for i, uid in enumerate(uids):
        n = lin[uid]
        key = (
            "source"
            if n["kind"] == "source"
            else n["kind"]
            if n["kind"] in ("seed", "snapshot")
            else n["layer"]
        )
        idx[uid] = f"n{len(idx)}"
        label = esc(n["name"])
        tex.append(
            chr(92)
            + f"node[lin={colour.get(key, 'ink')},text width={xstep - 0.5:.2f}cm] ({idx[uid]}) at ({d * xstep:.2f},{top - i * 1.05:.2f}) {{{label}}};"
        )
tex.append(chr(92) + "begin{scope}[on background layer]")
for uid in lin:
    for p in parents.get(uid, []):
        if p in lin and lin[uid]["kind"] != "source":
            tex.append(
                chr(92)
                + f"draw[->,line width=0.3pt,draw=ink!35] ({idx[p]}.east) to[out=0,in=180] ({idx[uid]}.west);"
            )
tex.append(chr(92) + "end{scope}")
tex.append(chr(92) + "end{tikzpicture}")
write("lineage.tex", chr(10).join(tex) + chr(10))
M["LineageNodes"] = str(len(lin))
M["LineageEdges"] = str(
    sum(
        1
        for u in lin
        for p in parents.get(u, [])
        if p in lin and lin[u]["kind"] != "source"
    )
)

# ------------------------------------------------------------ write macros
lines = ["% generated by scripts/report_data.py, do not edit"]
for k, v in sorted(M.items()):
    assert re.fullmatch(r"[A-Za-z]+", k), k
    lines.append(f"\\newcommand{{\\{k}}}{{{v}}}")
write("numbers.tex", "\n".join(lines) + "\n")
(OUT / "numbers.json").write_text(json.dumps(M, indent=1), encoding="utf-8")
print(f"wrote {len(M)} macros and {len(list(OUT.glob('*.tex')))} fragments to {OUT}")
