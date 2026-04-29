"""
Customer Churn Prediction Pipeline
Defines churn as: no purchase in the last 90 days (for active customers).
Trains a Random Forest classifier on behavioural features.
Outputs scored customer list with churn probability.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    classification_report, roc_auc_score, confusion_matrix
)
import warnings
warnings.filterwarnings("ignore")

DATA = Path(__file__).parent.parent / "data"
RAW  = DATA / "raw"
OUT  = DATA / "processed"
OUT.mkdir(exist_ok=True)

REF_DATE       = pd.Timestamp("2026-04-01")
CHURN_DAYS     = 90      # inactive threshold
LOOKBACK_DAYS  = 365     # feature window


def build_features(orders: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    completed = orders[orders["status"] == "completed"].copy()
    completed["order_date"] = pd.to_datetime(completed["order_date"])

    window_start = REF_DATE - pd.Timedelta(days=LOOKBACK_DAYS)
    windowed = completed[completed["order_date"] >= window_start].copy()

    feat = (
        windowed.groupby("customer_id")
        .agg(
            order_count=("order_id",       "nunique"),
            total_spend=("net_amount_vnd",  "sum"),
            avg_basket= ("net_amount_vnd",  "mean"),
            max_spend=  ("net_amount_vnd",  "max"),
            last_order= ("order_date",      "max"),
            first_order=("order_date",      "min"),
        )
        .reset_index()
    )

    feat["recency_days"]  = (REF_DATE - feat["last_order"]).dt.days
    feat["tenure_days"]   = (feat["last_order"] - feat["first_order"]).dt.days
    feat["avg_days_between_orders"] = (
        feat["tenure_days"] / (feat["order_count"] - 1).replace(0, np.nan)
    ).fillna(feat["tenure_days"])

    # Channel features
    ch = (
        windowed.groupby(["customer_id", "channel"])["order_id"]
        .nunique()
        .unstack(fill_value=0)
        .reset_index()
        .rename(columns={"In-Store": "ch_instore", "Online": "ch_online", "App": "ch_app"})
    )
    for col in ["ch_instore", "ch_online", "ch_app"]:
        if col not in ch.columns:
            ch[col] = 0

    feat = feat.merge(ch, on="customer_id", how="left")

    # Customer demographics
    cust = customers[["customer_id", "segment", "gender", "loyalty_points"]].copy()
    le_seg = LabelEncoder()
    le_gen = LabelEncoder()
    cust["segment_enc"] = le_seg.fit_transform(cust["segment"])
    cust["gender_enc"]  = le_gen.fit_transform(cust["gender"].fillna("M"))

    feat = feat.merge(cust, on="customer_id", how="left")

    # Label: churned = no purchase in last CHURN_DAYS days
    feat["churned"] = (feat["recency_days"] >= CHURN_DAYS).astype(int)

    return feat


FEATURE_COLS = [
    "order_count", "total_spend", "avg_basket", "max_spend",
    "recency_days", "tenure_days", "avg_days_between_orders",
    "ch_instore", "ch_online", "ch_app",
    "segment_enc", "gender_enc", "loyalty_points",
]


def train(feat: pd.DataFrame):
    X = feat[FEATURE_COLS].fillna(0)
    y = feat["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=10,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    # ── Evaluation ────────────────────────────────────────────
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    print("\n=== Churn Model Evaluation ===")
    print(f"ROC-AUC : {roc_auc_score(y_test, y_prob):.4f}")
    print(f"\n{classification_report(y_test, y_pred, target_names=['Active','Churned'])}")

    cv = cross_val_score(model, X, y, cv=StratifiedKFold(5), scoring="roc_auc")
    print(f"5-fold CV AUC: {cv.mean():.4f} ± {cv.std():.4f}")

    # ── Feature importance ────────────────────────────────────
    fi = (
        pd.Series(model.feature_importances_, index=FEATURE_COLS)
        .sort_values(ascending=False)
    )
    print("\n=== Feature Importance ===")
    print(fi.round(4).to_string())

    return model


def score_customers(model, feat: pd.DataFrame) -> pd.DataFrame:
    X = feat[FEATURE_COLS].fillna(0)
    feat = feat.copy()
    feat["churn_probability"] = model.predict_proba(X)[:, 1].round(4)
    feat["churn_risk_band"] = pd.cut(
        feat["churn_probability"],
        bins=[0, 0.3, 0.6, 0.8, 1.0],
        labels=["Low", "Medium", "High", "Critical"],
    )
    return feat.sort_values("churn_probability", ascending=False)


def main():
    orders    = pd.read_csv(RAW / "orders.csv",    parse_dates=["order_date"])
    customers = pd.read_csv(RAW / "customers.csv")

    print("Building features …")
    feat = build_features(orders, customers)
    print(f"  Customers: {len(feat):,}  |  Churn rate: {feat['churned'].mean():.1%}")

    model  = train(feat)
    scored = score_customers(model, feat)

    # High-priority intervention list
    high_risk = scored[
        (scored["churn_probability"] >= 0.6)
        & (scored["total_spend"] >= scored["total_spend"].quantile(0.5))
    ]
    print(f"\nHigh-risk & high-value customers (for retention campaign): {len(high_risk):,}")

    out_cols = [
        "customer_id", "segment", "total_spend", "recency_days",
        "order_count", "churn_probability", "churn_risk_band", "churned",
    ]
    scored[out_cols].to_csv(OUT / "churn_scores.csv", index=False)
    high_risk[out_cols].to_csv(OUT / "churn_high_risk.csv", index=False)
    print(f"Saved → {OUT / 'churn_scores.csv'}")
    print(f"Saved → {OUT / 'churn_high_risk.csv'}")


if __name__ == "__main__":
    main()
