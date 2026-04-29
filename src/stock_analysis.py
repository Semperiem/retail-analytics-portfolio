"""
Stock Health & Inventory Analysis
Identifies: out-of-stock, critical low, slow movers, and excess inventory.
Computes days-cover per SKU×store, flags items needing immediate action.
Outputs a prioritised replenishment report.
"""

import pandas as pd
import numpy as np
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
RAW  = DATA / "raw"
OUT  = DATA / "processed"
OUT.mkdir(exist_ok=True)

VELOCITY_DAYS = 90


def load():
    inv      = pd.read_csv(RAW / "inventory_snapshot.csv", parse_dates=["snapshot_date"])
    items    = pd.read_csv(RAW / "order_items.csv",        parse_dates=["order_date"])
    orders   = pd.read_csv(RAW / "orders.csv",             parse_dates=["order_date"])
    products = pd.read_csv(RAW / "products.csv")
    stores   = pd.read_csv(RAW / "stores.csv")
    return inv, items, orders, products, stores


def sales_velocity(items: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    ref_date = pd.Timestamp("2026-04-01")
    cutoff   = ref_date - pd.Timedelta(days=VELOCITY_DAYS)

    completed_ids = orders[orders["status"] == "completed"]["order_id"]
    recent = items[
        (items["order_id"].isin(completed_ids))
        & (items["order_date"] >= cutoff)
    ]

    vel = (
        recent.groupby(["product_id", "store_id"])
        .agg(units_sold_90d=("quantity", "sum"))
        .reset_index()
    )
    vel["daily_units"] = vel["units_sold_90d"] / VELOCITY_DAYS
    return vel


def classify_stock(row: pd.Series) -> str:
    if row["on_hand_units"] == 0:
        return "Out of Stock"
    if row["on_hand_units"] < row["min_stock_level"]:
        return "Critical Low"
    if row["on_hand_units"] < row["reorder_point"]:
        return "Below Reorder"
    if row["daily_units"] < 0.05 and row["on_hand_units"] > row["reorder_point"] * 3:
        return "Slow Mover / Excess"
    return "Healthy"


def main():
    inv, items, orders, products, stores = load()
    vel = sales_velocity(items, orders)

    # Use latest snapshot
    latest = inv[inv["snapshot_date"] == inv["snapshot_date"].max()].copy()

    merged = (
        latest
        .merge(vel[["product_id", "store_id", "daily_units"]], on=["product_id", "store_id"], how="left")
        .merge(stores[["store_id", "store_name", "region", "district"]], on="store_id", how="left")
    )
    merged["daily_units"] = merged["daily_units"].fillna(0)
    merged["computed_days_cover"] = np.where(
        merged["daily_units"] > 0,
        (merged["on_hand_units"] / merged["daily_units"]).round(1),
        np.nan
    )
    merged["stock_status"] = merged.apply(classify_stock, axis=1)

    # ── Summary ────────────────────────────────────────────────
    status_order = ["Out of Stock", "Critical Low", "Below Reorder", "Slow Mover / Excess", "Healthy"]
    summary = (
        merged.groupby("stock_status")
        .agg(
            sku_store_count=("product_id",     "count"),
            total_on_hand=  ("on_hand_units",  "sum"),
            stock_value_vnd=("stock_value_vnd","sum"),
        )
        .reindex(status_order)
        .dropna(how="all")
        .reset_index()
    )
    summary["stock_value_bn_vnd"] = (summary["stock_value_vnd"] / 1e9).round(2)

    print("\n=== Inventory Health Summary (latest snapshot) ===")
    print(summary[["stock_status","sku_store_count","total_on_hand","stock_value_bn_vnd"]].to_string(index=False))

    # Top 20 urgent items
    urgent = merged[merged["stock_status"].isin(["Out of Stock","Critical Low"])].copy()
    urgent = urgent.sort_values(["stock_status","stock_value_vnd"], ascending=[True,False])
    print(f"\nUrgent items (OOS / Critical): {len(urgent)}")
    print(urgent[["store_name","product_name","category","on_hand_units","reorder_point",
                  "daily_units","stock_status"]].head(20).to_string(index=False))

    # Slow movers (capital tied up)
    slow = merged[merged["stock_status"] == "Slow Mover / Excess"].copy()
    slow = slow.sort_values("stock_value_vnd", ascending=False)
    print(f"\nSlow Movers: {len(slow)} SKU×store combinations")
    print(slow[["store_name","product_name","category","on_hand_units","daily_units","stock_value_vnd"]].head(15).to_string(index=False))

    merged.to_csv(OUT / "stock_health_report.csv", index=False)
    urgent.to_csv(OUT / "urgent_replenishment.csv",  index=False)
    slow.to_csv(OUT   / "slow_movers.csv",           index=False)
    print(f"\nSaved → {OUT}/stock_health_report.csv")
    print(f"Saved → {OUT}/urgent_replenishment.csv")
    print(f"Saved → {OUT}/slow_movers.csv")


if __name__ == "__main__":
    main()
