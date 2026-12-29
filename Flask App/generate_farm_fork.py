"""Generate the 11 fictional CSV files for the Farm to Fork Power BI tutorial.

Usage:  pip install pandas numpy
        python generate_farm_to_fork_data.py
All data is simulated; amounts are in USD.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-11-30")           # last full month of activity
CALENDAR_END = pd.Timestamp("2026-12-31")  # covers late/pending delivery dates
OUT = Path("farm_to_fork_data")

rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- Dimensions
# category: (shelf life in days, products as (name, unit cost))
CATALOGUE = {
    "Vegetables": (10, [("Tomatoes", 1.2), ("Onions", 0.8), ("Potatoes", 0.7),
                        ("Spinach", 1.5), ("Carrots", 0.9), ("Bell Peppers", 2.1)]),
    "Fruits": (12, [("Bananas", 0.9), ("Mangoes", 1.8), ("Avocados", 2.0),
                    ("Lemons", 1.1), ("Pineapples", 1.6)]),
    "Dairy": (16, [("Milk", 1.0), ("Cheddar Cheese", 6.5), ("Yoghurt", 2.2),
                   ("Butter", 5.0), ("Cream", 3.4)]),
    "Meat": (7, [("Chicken Breast", 4.8), ("Beef Mince", 6.0),
                 ("Goat Meat", 7.2), ("Pork Chops", 5.4)]),
    "Seafood": (5, [("Tilapia Fillet", 5.8), ("Prawns", 9.5), ("Salmon", 12.0)]),
    "Bakery": (6, [("Burger Buns", 0.4), ("Bread Loaf", 1.3), ("Chapati Pack", 1.5)]),
    "Dry Goods": (180, [("Rice", 1.4), ("Wheat Flour", 0.9),
                        ("Cooking Oil", 2.6), ("Pasta", 1.3)]),
}

products = []
for category, (shelf, items) in CATALOGUE.items():
    for name, cost in items:
        products.append({
            "Product_ID": f"PRD{len(products) + 1:03d}",
            "Product_Name": name,
            "Category": category,
            "Unit_Cost": cost,
            "Unit_Price": round(cost * rng.uniform(1.35, 1.90), 2),
            "Shelf_Life_Days": shelf,
        })
dim_product = pd.DataFrame(products)

# Supplier name, region, categories supplied, probability of on-time delivery
SUPPLIERS = [
    ("Green Valley Farms", "Central", ["Vegetables", "Fruits"], 0.97),
    ("Highland Produce", "Rift Valley", ["Vegetables", "Fruits"], 0.88),
    ("Sunrise Dairy", "Central", ["Dairy"], 0.98),
    ("Lakeview Creamery", "Rift Valley", ["Dairy"], 0.84),
    ("Prime Cuts Ltd", "Nairobi", ["Meat"], 0.96),
    ("Savannah Meats", "Eastern", ["Meat"], 0.76),
    ("Ocean Fresh", "Coast", ["Seafood"], 0.91),
    ("City Bakers", "Nairobi", ["Bakery"], 0.99),
    ("Pantry Wholesale", "Nairobi", ["Dry Goods"], 0.95),
    ("Coastal Traders", "Coast", ["Dry Goods", "Seafood"], 0.72),
]
dim_supplier = pd.DataFrame(
    [{"Supplier_ID": f"SUP{i:02d}", "Supplier_Name": s[0], "Supplier_Region": s[1]}
     for i, s in enumerate(SUPPLIERS, 1)])
on_time_rate = {f"SUP{i:02d}": s[3] for i, s in enumerate(SUPPLIERS, 1)}
suppliers_for = {
    cat: [f"SUP{i:02d}" for i, s in enumerate(SUPPLIERS, 1) if cat in s[2]]
    for cat in CATALOGUE
}

dim_warehouse = pd.DataFrame({
    "Warehouse_ID": ["WH01", "WH02", "WH03", "WH04"],
    "Warehouse_Name": ["Nairobi Central Hub", "Mombasa Depot",
                       "Nakuru Depot", "Kisumu Depot"],
    "Warehouse_Region": ["Nairobi", "Coast", "Rift Valley", "Western"],
})

RESTAURANTS = [  # name, region, serving warehouse, size factor
    ("Acacia Grill", "Nairobi", "WH01", 1.5), ("Baobab Bistro", "Nairobi", "WH01", 1.2),
    ("Savanna Kitchen", "Nairobi", "WH01", 1.0), ("Urban Fork", "Nairobi", "WH01", 0.8),
    ("Coral Table", "Coast", "WH02", 1.3), ("Dhow House", "Coast", "WH02", 0.9),
    ("Flamingo Diner", "Rift Valley", "WH03", 1.0), ("Crater View Cafe", "Rift Valley", "WH03", 0.7),
    ("Lakeside Eatery", "Western", "WH04", 1.1), ("Sunset Plate", "Western", "WH04", 0.8),
]
dim_restaurant = pd.DataFrame(
    [{"Restaurant_ID": f"RST{i:02d}", "Restaurant_Name": r[0], "Region": r[1]}
     for i, r in enumerate(RESTAURANTS, 1)])

dates = pd.date_range(START, CALENDAR_END)
dim_date = pd.DataFrame({
    "Date": dates,
    "Year": dates.year,
    "Quarter": "Q" + dates.quarter.astype(str),
    "Month_Number": dates.month,
    "Month_Name": dates.strftime("%B"),
    "Day_Name": dates.strftime("%A"),
})

# --------------------------------------------------------------------- Sales
ITEMS_PER_DAY = 12  # products each restaurant records per day
sales = []
for day in pd.date_range(START, END):
    season = 1 + 0.12 * np.sin(2 * np.pi * day.dayofyear / 365)
    weekend = 1.25 if day.dayofweek >= 4 else 1.0
    growth = 1 + 0.10 * (day - START).days / 365
    for i, (_, _, warehouse, size) in enumerate(RESTAURANTS, 1):
        for p in rng.choice(len(products), ITEMS_PER_DAY, replace=False):
            item = products[p]
            demand = int(rng.poisson(18 * size * season * weekend * growth))
            short = 0
            if rng.random() < 0.08:  # occasional stockout
                short = int(round(demand * rng.uniform(0.1, 0.5)))
            sold = demand - short
            sales.append((day, f"RST{i:02d}", item["Product_ID"], warehouse,
                          demand, sold, short, item["Unit_Price"],
                          round(sold * item["Unit_Price"], 2),
                          round(sold * item["Unit_Cost"], 2)))
fact_sales = pd.DataFrame(sales, columns=[
    "Date", "Restaurant_ID", "Product_ID", "Warehouse_ID", "Demand_Qty",
    "Sold_Qty", "Unfulfilled_Qty", "Unit_Price", "Revenue", "COGS"])

# ------------------------------------------------- Purchases and deliveries
week = fact_sales["Date"] - pd.to_timedelta(fact_sales["Date"].dt.dayofweek, unit="D")
weekly = (fact_sales.assign(Week=week)
          .groupby(["Week", "Warehouse_ID", "Product_ID"])["Sold_Qty"]
          .sum().reset_index())
product_lookup = dim_product.set_index("Product_ID").to_dict("index")
distance_base = {"WH01": 90, "WH02": 420, "WH03": 160, "WH04": 340}

purchases, deliveries = [], []
for n, row in enumerate(weekly.itertuples(index=False), 1):
    item = product_lookup[row.Product_ID]
    supplier = str(rng.choice(suppliers_for[item["Category"]]))
    order_date = max(row.Week + pd.Timedelta(days=int(rng.integers(0, 5))), START)
    order_date = min(order_date, END)
    expected = order_date + pd.Timedelta(days=int(rng.integers(2, 6)))
    delay = (0 if rng.random() < on_time_rate[supplier]
             else int(rng.integers(1, 6)))
    actual = expected + pd.Timedelta(days=delay)
    if actual > END:
        actual = pd.NaT  # still pending at the data cut-off
    receipt = actual
    if pd.notna(receipt) and rng.random() < 0.005:
        receipt = pd.NaT  # deliberate data-quality gap

    qty = max(1, int(round(row.Sold_Qty * rng.uniform(1.02, 1.12))))
    unit_cost = round(item["Unit_Cost"] * rng.uniform(0.94, 1.07), 2)
    po_id, batch_id = f"PO{n:06d}", f"BAT{n:06d}"
    distance = round(distance_base[row.Warehouse_ID] * rng.uniform(0.8, 1.2), 1)

    purchases.append((po_id, batch_id, order_date, receipt, supplier,
                      row.Warehouse_ID, row.Product_ID, qty, unit_cost))
    deliveries.append((f"DEL{n:06d}", po_id, supplier, row.Warehouse_ID,
                       expected, actual, distance,
                       round(8 + distance * 0.12 + qty * 0.03 + rng.normal(0, 2), 2)))

fact_purchases = pd.DataFrame(purchases, columns=[
    "PO_ID", "Batch_ID", "Order_Date", "Receipt_Date", "Supplier_ID",
    "Warehouse_ID", "Product_ID", "Order_Qty", "Unit_Cost"])
fact_deliveries = pd.DataFrame(deliveries, columns=[
    "Delivery_ID", "PO_ID", "Supplier_ID", "Warehouse_ID",
    "Expected_Delivery_Date", "Actual_Delivery_Date", "Distance_KM",
    "Transport_Cost"])

# --------------------------------------------------------- Waste and inventory
month_ends = pd.date_range(START, END, freq=pd.offsets.MonthEnd())
waste, inventory = [], []
received = fact_purchases.merge(fact_deliveries[["PO_ID", "Actual_Delivery_Date"]])
received = received.dropna(subset=["Actual_Delivery_Date"])

for b in received.itertuples(index=False):
    shelf = product_lookup[b.Product_ID]["Shelf_Life_Days"]
    arrived = b.Actual_Delivery_Date
    expiry = arrived + pd.Timedelta(days=int(round(shelf * rng.uniform(0.8, 1.2))))

    if rng.random() < (0.05 if shelf > 100 else 0.30):
        waste_date = arrived + pd.Timedelta(
            days=int(rng.integers(1, min((expiry - arrived).days, 30) + 1)))
        if waste_date <= END:
            qty = max(1, int(round(b.Order_Qty * rng.uniform(0.02, 0.12))))
            reason = str(rng.choice(["Expired", "Spoiled", "Damaged", "Prep Loss"],
                                    p=[0.40, 0.30, 0.15, 0.15]))
            waste.append((waste_date, b.Product_ID, b.Warehouse_ID, b.Batch_ID,
                          qty, round(qty * b.Unit_Cost, 2), reason))

    for snap in month_ends[(month_ends >= arrived) & (month_ends <= expiry)]:
        age = (snap - arrived).days
        remaining = 1 - age / ((expiry - arrived).days + 1)
        if shelf > 100 and age > 45:
            continue  # dry goods are consumed well before expiry
        qty = int(round(b.Order_Qty * remaining * rng.uniform(0.25, 0.65)))
        if qty > 0:
            inventory.append((snap, b.Product_ID, b.Warehouse_ID, b.Batch_ID,
                              expiry, (expiry - snap).days, qty, b.Unit_Cost,
                              round(qty * b.Unit_Cost, 2)))

fact_waste = pd.DataFrame(waste, columns=[
    "Date", "Product_ID", "Warehouse_ID", "Batch_ID", "Waste_Qty",
    "Waste_Value", "Waste_Reason"]).sort_values("Date")
fact_waste.insert(0, "Waste_ID", [f"WST{i:06d}" for i in range(1, len(fact_waste) + 1)])

fact_inventory = pd.DataFrame(inventory, columns=[
    "Snapshot_Date", "Product_ID", "Warehouse_ID", "Batch_ID", "Expiry_Date",
    "Days_To_Expiry", "Qty_On_Hand", "Unit_Cost", "Inventory_Value"
]).sort_values(["Snapshot_Date", "Warehouse_ID", "Product_ID"])

# ------------------------------------------------------------------ Forecast
month = fact_sales["Date"].dt.to_period("M").dt.to_timestamp()
fact_forecast = (fact_sales.assign(Forecast_Month=month)
                 .groupby(["Forecast_Month", "Restaurant_ID", "Product_ID"])
                 ["Demand_Qty"].sum().reset_index())
noise = rng.normal(1.0, 0.12, len(fact_forecast)).clip(0.65, 1.35)
fact_forecast["Forecast_Qty"] = (fact_forecast.pop("Demand_Qty") * noise).round().astype(int)

# Sales only needed Warehouse_ID to plan purchases; the model doesn't use it
fact_sales = fact_sales.drop(columns="Warehouse_ID")
fact_sales.insert(0, "Sales_ID", [f"SAL{i:07d}" for i in range(1, len(fact_sales) + 1)])

# ------------------------------------------------------------ Checks and save
tables = {
    "DimDate": dim_date, "DimProduct": dim_product,
    "DimSupplier": dim_supplier, "DimRestaurant": dim_restaurant,
    "DimWarehouse": dim_warehouse, "FactSales": fact_sales,
    "FactPurchases": fact_purchases, "FactInventory": fact_inventory,
    "FactDeliveries": fact_deliveries, "FactWaste": fact_waste,
    "FactForecast": fact_forecast,
}

for dim, key in [("DimProduct", "Product_ID"), ("DimSupplier", "Supplier_ID"),
                 ("DimRestaurant", "Restaurant_ID"), ("DimWarehouse", "Warehouse_ID")]:
    assert tables[dim][key].is_unique, f"Duplicate key in {dim}"
    for name, df in tables.items():
        if name.startswith("Fact") and key in df:
            assert df[key].isin(tables[dim][key]).all(), f"Orphan {key} in {name}"

OUT.mkdir(exist_ok=True)
for name, df in tables.items():
    df.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d")
    print(f"{name:<16}{len(df):>9,} rows")
print(f"\nSaved to {OUT.resolve()}")