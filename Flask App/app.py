from pathlib import Path
from flask import Flask, jsonify, render_template, request
import pandas as pd

import queries

DATA_DIR = Path(__file__).parent / "farm_to_fork_data"
app = Flask(__name__)


def load():
    d = {}
    for name in ["DimDate", "DimProduct", "DimSupplier", "DimRestaurant",
                 "DimWarehouse", "FactSales", "FactPurchases", "FactInventory",
                 "FactDeliveries", "FactWaste", "FactForecast"]:
        df = pd.read_csv(DATA_DIR / f"{name}.csv")
        for col in df.columns:
            if "Date" in col or col.endswith("_Month") or col == "Week":
                df[col] = pd.to_datetime(df[col], errors="coerce")
        d[name] = df
    return d


DATA = load()


def get_filters():
    """Extract the supported query-string filters from the request."""
    keys = ("year", "quarter", "month", "category",
            "supplier", "warehouse", "restaurant", "region")
    return {k: request.args.get(k) for k in keys if request.args.get(k)}


def ok(payload):
    """Wrap a payload with the applied filters for easy debugging."""
    return jsonify({"filters": get_filters(), "data": payload})


# ---------------------------------------------------------------- routes
@app.route("/api/filters")
def filters():
    return jsonify(queries.available_filters(DATA))


@app.route("/api/kpis")
def kpis():
    return ok(queries.kpis(DATA, get_filters()))


@app.route("/api/revenue_by_date")
def revenue_by_date():
    return ok(queries.revenue_by_date(DATA, get_filters()))


@app.route("/api/unit_cost_by_product")
def unit_cost_by_product():
    return ok(queries.unit_cost_by_product(DATA, get_filters()))


@app.route("/api/shelf_life_by_category")
def shelf_life_by_category():
    return ok(queries.shelf_life_by_category(DATA, get_filters()))


@app.route("/api/transport_by_month")
def transport_by_month():
    return ok(queries.transport_by_month(DATA, get_filters()))


@app.route("/api/transport_by_quarter")
def transport_by_quarter():
    return ok(queries.transport_by_quarter(DATA, get_filters()))


@app.route("/api/forecast_by_month")
def forecast_by_month():
    return ok(queries.forecast_by_month(DATA, get_filters()))


@app.route("/api/forecast_by_quarter")
def forecast_by_quarter():
    return ok(queries.forecast_by_quarter(DATA, get_filters()))


@app.route("/api/inventory_by_month")
def inventory_by_month():
    return ok(queries.inventory_by_month(DATA, get_filters()))


@app.route("/api/revenue_profit_by_date")
def revenue_profit_by_date():
    return ok(queries.revenue_profit_by_date(DATA, get_filters()))


@app.route("/api/demand_stockout_by_date")
def demand_stockout_by_date():
    return ok(queries.demand_stockout_by_date(DATA, get_filters()))


@app.route("/api/waste_by_reason")
def waste_by_reason():
    return ok(queries.waste_by_reason(DATA, get_filters()))


@app.route("/api/waste_by_month")
def waste_by_month():
    return ok(queries.waste_by_month(DATA, get_filters()))


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True, port=5000)