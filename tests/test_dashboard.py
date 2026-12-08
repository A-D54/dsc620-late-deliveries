import pandas as pd

from dashboard.app import category_figure, seller_history_figure, seller_history_options


def seller_history(rows):
    """rows: list of (seller_id, [tiers...]), each tier becomes one version."""
    records = []
    for seller_id, tiers in rows:
        for i, tier in enumerate(tiers, start=1):
            records.append(
                {
                    "seller_id": seller_id,
                    "on_time_tier": tier,
                    "orders_so_far": i * 5,
                    "rolling_on_time_rate": 0.8,
                    "version": i,
                }
            )
    return pd.DataFrame.from_records(records)


def categories(n=20):
    return pd.DataFrame(
        {
            "category": [f"cat_{i:02d}" for i in range(n)],
            "late_items": list(range(n)),
            "delivered_items": [1000 - 10 * i for i in range(n)],
        }
    ).assign(late_rate=lambda d: d["late_items"] / d["delivered_items"])


def test_category_chart_by_rate_shows_the_highest_rates():
    df = categories()
    shown = set(category_figure(df, "late_rate").data[0].y)
    assert shown == set(df.nlargest(15, "late_rate")["category"])


def test_category_chart_by_volume_shows_the_largest_categories():
    df = categories()
    shown = set(category_figure(df, "delivered_items").data[0].y)
    assert shown == set(df.nlargest(15, "delivered_items")["category"])


def test_seller_history_options_rank_by_most_versions_first():
    df = seller_history(
        [
            ("short_seller", ["Poor", "Average"]),
            ("long_seller", ["Poor", "Average", "Good", "Average"]),
        ]
    )
    options = seller_history_options(df)
    assert [o["value"] for o in options] == ["long_seller", "short_seller"]
    assert "4 tier versions" in options[0]["label"]


def test_seller_history_figure_plots_only_the_selected_seller_in_order():
    df = seller_history(
        [
            ("seller_a", ["Poor", "Average", "Good"]),
            ("seller_b", ["Good", "Average"]),
        ]
    )
    fig = seller_history_figure(df, "seller_a")
    assert list(fig.data[0].x) == [5, 10, 15]
    assert list(fig.data[0].customdata[:, 0]) == ["Poor", "Average", "Good"]
