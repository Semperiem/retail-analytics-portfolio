"""
RFM Customer Segmentation
Scores and labels all active customers, then produces a segment summary
and exports results to data/processed/rfm_results.csv.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

DATA = Path(__file__).parent.parent / "data"
RAW  = DATA / "raw"
OUT  = DATA / "processed"
OUT.mkdir(exist_ok=True)

REF_DATE = pd.Timestamp("2026-04-01")


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    orders  = pd.read_csv(RAW / "orders.csv",  parse_dates=["order_date"])
    customers = pd.read_csv(RAW / "customers.csv")
    return orders, customers


def build_rfm(orders: pd.DataFrame) -> pd.DataFrame:
    completed = orders[orders["status"] == "completed"].copy()

    rfm = (
        completed.groupby("customer_id")
        .agg(
            last_order_date=("order_date", "max"),
            frequency=("order_id", "nunique"),
            monetary=("net_amount_vnd", "sum"),
        )
        .reset_index()
    )
    rfm["recency"] = (REF_DATE - rfm["last_order_date"]).dt.days
    return rfm


def score(rfm: pd.DataFrame) -> pd.DataFrame:
    rfm["r_score"] = pd.qcut(rfm["recency"],   5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"),  5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["rfm_avg"] = (rfm["r_score"] + rfm["f_score"] + rfm["m_score"]) / 3
    rfm["rfm_code"] = (
        rfm["r_score"].astype(str)
        + rfm["f_score"].astype(str)
        + rfm["m_score"].astype(str)
    )
    return rfm


SEGMENT_MAP = {
    lambda r, f, m: r >= 4 and f >= 4 and m >= 4: "Champions",
    lambda r, f, m: r >= 3 and f >= 3:            "Loyal Customers",
    lambda r, f, m: r >= 4 and f <= 2:            "Recent Customers",
    lambda r, f, m: r >= 3 and m >= 3:            "Potential Loyalists",
    lambda r, f, m: r <= 2 and f >= 3 and m >= 3: "At Risk",
    lambda r, f, m: r <= 2 and f >= 4 and m >= 4: "Cannot Lose Them",
    lambda r, f, m: r <= 2 and f <= 2 and m <= 2: "Lost / Hibernating",
    lambda r, f, m: r == 3 and f <= 3 and m <= 3: "About to Sleep",
}


def label_segment(row: pd.Series) -> str:
    r, f, m = row["r_score"], row["f_score"], row["m_score"]
    for condition, label in SEGMENT_MAP.items():
        if condition(r, f, m):
            return label
    return "Needs Attention"


def main():
    orders, customers = load()
    rfm = build_rfm(orders)
    rfm = score(rfm)
    rfm["rfm_segment"] = rfm.apply(label_segment, axis=1)

    enriched = rfm.merge(
        customers[["customer_id", "full_name", "gender", "district", "segment", "loyalty_points"]],
        on="customer_id",
        how="left",
    )

    # ── Summary ────────────────────────────────────────────────
    summary = (
        enriched.groupby("rfm_segment")
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .round(0)
        .sort_values("total_revenue", ascending=False)
        .reset_index()
    )
    summary["revenue_share_pct"] = (
        summary["total_revenue"] / summary["total_revenue"].sum() * 100
    ).round(1)

    print("\n=== RFM Segment Summary ===")
    print(summary.to_string(index=False))
    print(f"\nTotal customers scored: {len(enriched):,}")

    # ── Key insights ───────────────────────────────────────────
    champions = enriched[enriched["rfm_segment"] == "Champions"]
    at_risk   = enriched[enriched["rfm_segment"] == "At Risk"]
    print(f"\nChampions  : {len(champions):,} customers | avg spend {champions['monetary'].mean():,.0f} VND")
    print(f"At Risk    : {len(at_risk):,} customers | avg days since last order {at_risk['recency'].mean():.0f}")

    # ── Export ─────────────────────────────────────────────────
    enriched.to_csv(OUT / "rfm_results.csv", index=False)
    summary.to_csv(OUT / "rfm_summary.csv",  index=False)
    print(f"\nSaved → {OUT / 'rfm_results.csv'}")
    print(f"Saved → {OUT / 'rfm_summary.csv'}")


if __name__ == "__main__":
    main()
