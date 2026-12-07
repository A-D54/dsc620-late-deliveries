import pandas as pd

from dashboard.app import category_figure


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
