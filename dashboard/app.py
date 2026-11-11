"""Dash app — answers the late-deliveries question from the warehouse.

Stub only for now: real charts land once fact_order_item and its dimensions exist.

Run with: python dashboard/app.py
"""
from dash import Dash, html

app = Dash(__name__)
app.layout = html.Div("Dashboard placeholder -- charts land once the warehouse is built.")

if __name__ == "__main__":
    app.run(debug=True)
