"""
A/B Testing Framework
Evaluates promotional campaign uplift using two-sample proportion
and revenue t-tests. Computes statistical significance, effect size,
and a go/no-go recommendation for budget reallocation.

Usage:
    python src/ab_testing.py --promo PR008 --control-months 2024-10 2024-11
"""

import argparse
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

DATA = Path(__file__).parent.parent / "data"
RAW  = DATA / "raw"
OUT  = DATA / "processed"
OUT.mkdir(exist_ok=True)


def load_data():
    orders = pd.read_csv(RAW / "orders.csv", parse_dates=["order_date"])
    items  = pd.read_csv(RAW / "order_items.csv", parse_dates=["order_date"])
    promos = pd.read_csv(RAW / "promotions.csv",
                         parse_dates=["start_date", "end_date"])
    return orders, items, promos


def get_promo_window(promos: pd.DataFrame, promo_id: str) -> tuple:
    row = promos[promos["promo_id"] == promo_id].iloc[0]
    return row["start_date"].date(), row["end_date"].date()


def build_daily_metrics(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    completed = orders[orders["status"] == "completed"].copy()
    merged = completed.merge(items[["order_id", "promo_id"]], on="order_id", how="left")

    daily = (
        completed.groupby(completed["order_date"].dt.date)
        .agg(
            order_count=("order_id",        "nunique"),
            revenue=    ("net_amount_vnd",   "sum"),
            avg_basket= ("net_amount_vnd",   "mean"),
            discount=   ("discount_amount_vnd", "sum"),
        )
        .reset_index()
        .rename(columns={"order_date": "date"})
    )
    return daily


class ABTest:
    def __init__(self, control: pd.Series, treatment: pd.Series, metric_name: str):
        self.control   = control.dropna()
        self.treatment = treatment.dropna()
        self.metric    = metric_name

    def run(self, alpha: float = 0.05) -> dict:
        n_c, n_t   = len(self.control), len(self.treatment)
        mean_c     = self.control.mean()
        mean_t     = self.treatment.mean()
        uplift_abs = mean_t - mean_c
        uplift_pct = uplift_abs / mean_c * 100 if mean_c != 0 else np.nan

        # Welch's t-test (unequal variances)
        t_stat, p_val = stats.ttest_ind(self.treatment, self.control, equal_var=False)

        # Cohen's d effect size
        pooled_std = np.sqrt(
            (self.control.std() ** 2 + self.treatment.std() ** 2) / 2
        )
        cohens_d = uplift_abs / pooled_std if pooled_std > 0 else 0

        # 95% CI on uplift
        se = np.sqrt(
            self.treatment.var() / n_t + self.control.var() / n_c
        )
        ci_lo = uplift_abs - 1.96 * se
        ci_hi = uplift_abs + 1.96 * se

        sig = p_val < alpha
        recommendation = (
            "LAUNCH" if (sig and uplift_pct > 5)
            else "STOP"  if (sig and uplift_pct < 0)
            else "EXTEND TEST"
        )

        return {
            "metric":          self.metric,
            "n_control":       n_c,
            "n_treatment":     n_t,
            "mean_control":    round(mean_c, 2),
            "mean_treatment":  round(mean_t, 2),
            "uplift_abs":      round(uplift_abs, 2),
            "uplift_pct":      round(uplift_pct, 2),
            "ci_95_low":       round(ci_lo, 2),
            "ci_95_high":      round(ci_hi, 2),
            "t_statistic":     round(t_stat, 4),
            "p_value":         round(p_val, 4),
            "significant":     sig,
            "cohens_d":        round(cohens_d, 4),
            "recommendation":  recommendation,
        }


def print_result(res: dict):
    sig_str = "YES ✓" if res["significant"] else "NO ✗"
    print(f"\n{'─'*55}")
    print(f"  Metric     : {res['metric']}")
    print(f"  Control    : {res['mean_control']:>12,.1f}  (n={res['n_control']})")
    print(f"  Treatment  : {res['mean_treatment']:>12,.1f}  (n={res['n_treatment']})")
    print(f"  Uplift     : {res['uplift_abs']:>+12,.1f}  ({res['uplift_pct']:+.1f}%)")
    print(f"  95% CI     : [{res['ci_95_low']:,.1f}, {res['ci_95_high']:,.1f}]")
    print(f"  p-value    : {res['p_value']:.4f}  (significant: {sig_str})")
    print(f"  Cohen's d  : {res['cohens_d']:.4f}")
    print(f"  → {res['recommendation']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--promo",           default="PR008",
                        help="Promotion ID to evaluate (e.g. PR008)")
    parser.add_argument("--control-months",  nargs="+",
                        default=["2024-09", "2024-10"],
                        help="YYYY-MM months used as pre-promo baseline")
    args = parser.parse_args()

    orders, items, promos = load_data()
    daily = build_daily_metrics(orders, items)
    daily["date"] = pd.to_datetime(daily["date"])
    daily["month"] = daily["date"].dt.strftime("%Y-%m")

    if args.promo not in promos["promo_id"].values:
        raise ValueError(f"Promo {args.promo!r} not found. Available: {promos['promo_id'].tolist()}")

    start, end = get_promo_window(promos, args.promo)
    promo_row  = promos[promos["promo_id"] == args.promo].iloc[0]

    treatment = daily[
        (daily["date"].dt.date >= start)
        & (daily["date"].dt.date <= end)
    ]
    control = daily[daily["month"].isin(args.control_months)]

    print(f"\n{'='*55}")
    print(f"  A/B Test: {promo_row['promo_name']}")
    print(f"  Control : {args.control_months}")
    print(f"  Test    : {start} → {end}")
    print(f"  Discount: {float(promo_row['discount_rate']):.0%}")
    print(f"{'='*55}")

    results = []
    for metric in ["revenue", "order_count", "avg_basket"]:
        test = ABTest(control[metric], treatment[metric], metric)
        res  = test.run()
        print_result(res)
        results.append(res)

    # ROI estimate
    avg_daily_discount = (
        orders[
            (orders["order_date"].dt.date >= start)
            & (orders["order_date"].dt.date <= end)
            & (orders["status"] == "completed")
        ]["discount_amount_vnd"].sum()
        / max((end - start).days, 1)
    )
    avg_daily_uplift = results[0]["uplift_abs"]
    roi_pct = (avg_daily_uplift - avg_daily_discount) / avg_daily_discount * 100 if avg_daily_discount else np.nan
    print(f"\n  Est. ROI (revenue uplift / discount cost): {roi_pct:+.1f}%\n")

    pd.DataFrame(results).to_csv(OUT / f"ab_test_{args.promo}.csv", index=False)
    print(f"Saved → {OUT / f'ab_test_{args.promo}.csv'}")


if __name__ == "__main__":
    main()
