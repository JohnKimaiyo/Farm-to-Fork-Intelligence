"""Query / aggregation layer for the Farm-to-Fork Flask app.

Every function accepts an optional `filters` dict with any of:
    year       : int or str ("2025")
    quarter    : "Q1".."Q4"
    month      : int 1..12
    category   : str (product category)
    supplier   : str (Supplier_ID)
    warehouse  : str (Warehouse_ID)
    restaurant : str (Restaurant_ID)
    region     : str (warehouse region OR restaurant region)
Missing / empty values are ignored.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ------------------------------------------------------------------ helpers
def _get(filters, key):
    v = (filters or {}).get(key)
    if v is None or v == "" or (isinstance(v, list) and not v):
        return None
    return v


def _as_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _date_mask(df, date_col, filters):
    """Apply year / quarter / month filters to a date column."""
    mask = pd.Series(True, index=df.index)
    if date_col not in df.columns:
        return mask
    s = df[date_col]
    if not pd.api.types.is_datetime64_any_dtype(s):
        s = pd.to_datetime(s, errors="coerce")

    y = _as_int(_get(filters, "year"))
    if y is not None:
        mask &= s.dt.year == y

    q = _get(filters, "quarter")
    if q:
        qn = _as_int(str(q).upper().replace("Q", ""))
        if qn:
            mask &= s.dt.quarter == qn

    m = _as_int(_get(filters, "month"))
    if m is not None:
        mask &= s.dt.month == m

    return mask


def _product_mask(products, filters):
    mask = pd.Series(True, index=products.index)
    cat = _get(filters, "category")
    if cat:
        mask &= products["Category"] == cat
    return mask


def _warehouse_mask(df, filters):
    mask = pd.Series(True, index=df.index)
    wh = _get(filters, "warehouse")
    if wh and "Warehouse_ID" in df.columns:
        mask &= df["Warehouse_ID"] == wh
    return mask


def _supplier_mask(df, filters):
    mask = pd.Series(True, index=df.index)
    sup = _get(filters, "supplier")
    if sup and "Supplier_ID" in df.columns:
        mask &= df["Supplier_ID"] == sup
    return mask


def _restaurant_mask(df, filters):
    mask = pd.Series(True, index=df.index)
    rst = _get(filters, "restaurant")
    if rst and "Restaurant_ID" in df.columns:
        mask &= df["Restaurant_ID"] == rst
    return mask


def _region_mask(df, filters, region_col):
    mask = pd.Series(True, index=df.index)
    reg = _get(filters, "region")
    if reg and region_col in df.columns:
        mask &= df[region_col] == reg
    return mask


# ---------------------------------------------------------------- filter values
def available_filters(data):
    """Return all distinct slicer values for the UI."""
    p = data["DimProduct"]
    s = data["FactSales"]
    out = {
        "year": sorted(s["Date"].dt.year.dropna().unique().astype(int).tolist()),
        "quarter": ["Q1", "Q2", "Q3", "Q4"],
        "month": [{"value": i, "label": pd.Timestamp(2025, i, 1).strftime("%B")}
                  for i in range(1, 13)],
        "category": sorted(p["Category"].dropna().unique().tolist()),
        "supplier": [{"value": r.Supplier_ID, "label": r.Supplier_Name}
                     for r in data["DimSupplier"].itertuples()],
        "warehouse": [{"value": r.Warehouse_ID, "label": r.Warehouse_Name}
                      for r in data["DimWarehouse"].itertuples()],
        "restaurant": [{"value": r.Restaurant_ID, "label": r.Restaurant_Name}
                       for r in data["DimRestaurant"].itertuples()],
        "region": sorted(set(
            data["DimWarehouse"]["Warehouse_Region"].dropna().tolist()
            + data["DimRestaurant"]["Region"].dropna().tolist()
        )),
    }
    return out


# ---------------------------------------------------------------- KPI
def kpis(data, filters):
    sales = data["FactSales"]
    inv = data["FactInventory"]
    prod = data["DimProduct"]

    # product-category filter on sales (via Product_ID)
    pmask = _product_mask(prod, filters)
    allowed_products = set(prod.loc[pmask, "Product_ID"])

    smask = (_date_mask(sales, "Date", filters)
             & _restaurant_mask(sales, filters)
             & sales["Product_ID"].isin(allowed_products))
    s = sales[smask]

    # region filter on sales: needs Restaurant -> Region mapping
    reg = _get(filters, "region")
    if reg:
        rmap = data["DimRestaurant"].set_index("Restaurant_ID")["Region"]
        s = s[s["Restaurant_ID"].map(rmap) == reg]

    imask = (_date_mask(inv, "Snapshot_Date", filters)
             & _warehouse_mask(inv, filters)
             & inv["Product_ID"].isin(allowed_products))
    inv_f = inv[imask]

    revenue = float(s["Revenue"].sum())
    cogs = float(s["COGS"].sum())
    gp = revenue - cogs
    margin = (gp / revenue) if revenue else 0.0

    return {
        "total_revenue": round(revenue, 2),
        "gross_profit": round(gp, 2),
        "gross_margin_pct": round(margin, 4),
        "inventory_value": round(float(inv_f["Inventory_Value"].sum()), 2),
        "count_dates": int(s["Date"].nunique()),
    }


# ---------------------------------------------------------------- page 1
def revenue_by_date(data, filters):
    sales = data["FactSales"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    mask = (_date_mask(sales, "Date", filters)
            & _restaurant_mask(sales, filters)
            & sales["Product_ID"].isin(allowed))
    s = sales[mask]

    reg = _get(filters, "region")
    if reg:
        rmap = data["DimRestaurant"].set_index("Restaurant_ID")["Region"]
        s = s[s["Restaurant_ID"].map(rmap) == reg]

    daily = (s.groupby("Date", as_index=False)["Revenue"].sum()
               .sort_values("Revenue", ascending=False)
               .reset_index(drop=True))
    return {
        "labels": list(range(1, len(daily) + 1)),
        "values": [round(float(v), 2) for v in daily["Revenue"]],
    }


# ---------------------------------------------------------------- page 2
def unit_cost_by_product(data, filters):
    p = data["DimProduct"]
    p = p[_product_mask(p, filters)].sort_values("Unit_Cost", ascending=True)
    return {
        "labels": p["Product_Name"].tolist(),
        "unit_cost": [round(float(v), 2) for v in p["Unit_Cost"]],
        "unit_price": [round(float(v), 2) for v in p["Unit_Price"]],
        "shelf_life": p["Shelf_Life_Days"].astype(int).tolist(),
    }


def shelf_life_by_category(data, filters):
    p = data["DimProduct"]
    p = p[_product_mask(p, filters)]
    g = (p.groupby("Category", as_index=False)["Shelf_Life_Days"].sum()
          .sort_values("Shelf_Life_Days", ascending=False))
    return {
        "labels": g["Category"].tolist(),
        "values": g["Shelf_Life_Days"].astype(int).tolist(),
    }


# ---------------------------------------------------------------- page 3
def transport_by_month(data, filters):
    d = data["FactDeliveries"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    d = d[_date_mask(d, "Expected_Delivery_Date", filters)
          & _supplier_mask(d, filters)
          & _warehouse_mask(d, filters)]

    if allowed and len(allowed) < prod["Product_ID"].nunique():
        # deliveries don't carry Product_ID; go through purchases
        pmap = data["FactPurchases"].set_index("PO_ID")["Product_ID"]
        d = d[d["PO_ID"].map(pmap).isin(allowed)]

    reg = _get(filters, "region")
    if reg:
        wmap = data["DimWarehouse"].set_index("Warehouse_ID")["Warehouse_Region"]
        d = d[d["Warehouse_ID"].map(wmap) == reg]

    d = d.copy()
    d["Month_Num"] = d["Expected_Delivery_Date"].dt.month
    d["Month"] = d["Expected_Delivery_Date"].dt.strftime("%B")
    g = (d.groupby(["Month_Num", "Month"], as_index=False)
          .agg(transport_cost=("Transport_Cost", "sum"),
               deliveries=("Delivery_ID", "count"),
               distance_km=("Distance_KM", "sum"))
          .sort_values("Month_Num"))
    return {
        "labels": g["Month"].tolist(),
        "transport_cost": [round(float(v), 2) for v in g["transport_cost"]],
        "deliveries": g["deliveries"].astype(int).tolist(),
        "distance_km": [round(float(v), 2) for v in g["distance_km"]],
    }


def transport_by_quarter(data, filters):
    d = data["FactDeliveries"]
    d = d[_date_mask(d, "Expected_Delivery_Date", filters)
          & _supplier_mask(d, filters)
          & _warehouse_mask(d, filters)]
    d = d.copy()
    d["Quarter"] = "Q" + d["Expected_Delivery_Date"].dt.quarter.astype(str)
    g = (d.groupby("Quarter", as_index=False)
          .agg(transport_cost=("Transport_Cost", "sum"),
               deliveries=("Delivery_ID", "count"))
          .sort_values("Quarter"))
    return {
        "labels": g["Quarter"].tolist(),
        "transport_cost": [round(float(v), 2) for v in g["transport_cost"]],
        "deliveries": g["deliveries"].astype(int).tolist(),
    }


# ---------------------------------------------------------------- page 4
def forecast_by_month(data, filters):
    f = data["FactForecast"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    f = f[_date_mask(f, "Forecast_Month", filters)
          & _restaurant_mask(f, filters)
          & f["Product_ID"].isin(allowed)]
    f = f.copy()
    f["Month_Num"] = f["Forecast_Month"].dt.month
    f["Month"] = f["Forecast_Month"].dt.strftime("%B")
    g = (f.groupby(["Month_Num", "Month"], as_index=False)["Forecast_Qty"].sum()
          .sort_values("Month_Num"))
    return {
        "labels": g["Month"].tolist(),
        "values": g["Forecast_Qty"].astype(int).tolist(),
    }


def forecast_by_quarter(data, filters):
    f = data["FactForecast"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    f = f[_date_mask(f, "Forecast_Month", filters)
          & _restaurant_mask(f, filters)
          & f["Product_ID"].isin(allowed)].copy()
    f["Quarter"] = "Q" + f["Forecast_Month"].dt.quarter.astype(str)
    g = (f.groupby("Quarter", as_index=False)["Forecast_Qty"].sum()
          .sort_values("Quarter"))
    return {
        "labels": g["Quarter"].tolist(),
        "values": g["Forecast_Qty"].astype(int).tolist(),
    }


# ---------------------------------------------------------------- page 5
def inventory_by_month(data, filters, at_risk_days=7):
    inv = data["FactInventory"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    i = inv[_date_mask(inv, "Snapshot_Date", filters)
            & _warehouse_mask(inv, filters)
            & inv["Product_ID"].isin(allowed)].copy()

    reg = _get(filters, "region")
    if reg:
        wmap = data["DimWarehouse"].set_index("Warehouse_ID")["Warehouse_Region"]
        i = i[i["Warehouse_ID"].map(wmap) == reg]

    i["Month_Num"] = i["Snapshot_Date"].dt.month
    i["Month"] = i["Snapshot_Date"].dt.strftime("%B")
    i["At_Risk"] = np.where(i["Days_To_Expiry"] <= at_risk_days,
                            i["Inventory_Value"], 0)
    g = (i.groupby(["Month_Num", "Month"], as_index=False)
          .agg(inventory_value=("Inventory_Value", "sum"),
               inventory_qty=("Qty_On_Hand", "sum"),
               at_risk=("At_Risk", "sum"))
          .sort_values("Month_Num"))
    return {
        "labels": g["Month"].tolist(),
        "inventory_value": [round(float(v), 2) for v in g["inventory_value"]],
        "inventory_qty": [int(v) for v in g["inventory_qty"]],
        "at_risk": [round(float(v), 2) for v in g["at_risk"]],
    }


# ---------------------------------------------------------------- page 6
def revenue_profit_by_date(data, filters):
    sales = data["FactSales"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    s = sales[_date_mask(sales, "Date", filters)
              & _restaurant_mask(sales, filters)
              & sales["Product_ID"].isin(allowed)].copy()

    reg = _get(filters, "region")
    if reg:
        rmap = data["DimRestaurant"].set_index("Restaurant_ID")["Region"]
        s = s[s["Restaurant_ID"].map(rmap) == reg]

    s["Profit"] = s["Revenue"] - s["COGS"]
    g = (s.groupby("Date", as_index=False)
          .agg(revenue=("Revenue", "sum"), profit=("Profit", "sum"))
          .sort_values("Date"))
    return {
        "labels": g["Date"].dt.strftime("%Y-%m-%d").tolist(),
        "revenue": [round(float(v), 2) for v in g["revenue"]],
        "profit": [round(float(v), 2) for v in g["profit"]],
    }


def demand_stockout_by_date(data, filters):
    sales = data["FactSales"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    s = sales[_date_mask(sales, "Date", filters)
              & _restaurant_mask(sales, filters)
              & sales["Product_ID"].isin(allowed)].copy()

    reg = _get(filters, "region")
    if reg:
        rmap = data["DimRestaurant"].set_index("Restaurant_ID")["Region"]
        s = s[s["Restaurant_ID"].map(rmap) == reg]

    s["Stockout_Rate"] = np.where(
        s["Demand_Qty"] > 0, s["Unfulfilled_Qty"] / s["Demand_Qty"], 0)
    g = (s.groupby("Date", as_index=False)
          .agg(demand=("Demand_Qty", "sum"),
               stockout_rate=("Stockout_Rate", "mean"))
          .sort_values("Date"))
    return {
        "labels": g["Date"].dt.strftime("%Y-%m-%d").tolist(),
        "demand": g["demand"].astype(int).tolist(),
        "stockout_rate": [round(float(v) * 100, 2) for v in g["stockout_rate"]],
    }


# ---------------------------------------------------------------- page 7
def waste_by_reason(data, filters):
    w = data["FactWaste"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    w = w[_date_mask(w, "Date", filters)
          & _warehouse_mask(w, filters)
          & w["Product_ID"].isin(allowed)]

    reg = _get(filters, "region")
    if reg:
        wmap = data["DimWarehouse"].set_index("Warehouse_ID")["Warehouse_Region"]
        w = w[w["Warehouse_ID"].map(wmap) == reg]

    g = (w.groupby("Waste_Reason", as_index=False)["Waste_Value"].sum()
          .sort_values("Waste_Value", ascending=False))
    return {
        "labels": g["Waste_Reason"].tolist(),
        "values": [round(float(v), 2) for v in g["Waste_Value"]],
    }


def waste_by_month(data, filters):
    w = data["FactWaste"]
    prod = data["DimProduct"]
    allowed = set(prod.loc[_product_mask(prod, filters), "Product_ID"])

    w = w[_date_mask(w, "Date", filters)
          & _warehouse_mask(w, filters)
          & w["Product_ID"].isin(allowed)].copy()

    reg = _get(filters, "region")
    if reg:
        wmap = data["DimWarehouse"].set_index("Warehouse_ID")["Warehouse_Region"]
        w = w[w["Warehouse_ID"].map(wmap) == reg]

    w["Month_Num"] = w["Date"].dt.month
    w["Month"] = w["Date"].dt.strftime("%B")
    g = (w.groupby(["Month_Num", "Month"], as_index=False)["Waste_Value"].sum()
          .sort_values("Month_Num"))
    return {
        "labels": g["Month"].tolist(),
        "values": [round(float(v), 2) for v in g["Waste_Value"]],
    }