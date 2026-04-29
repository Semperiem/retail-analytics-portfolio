# Retail Analytics Portfolio

End-to-end analytics portfolio for a multi-store FMCG retail chain operating across Ho Chi Minh City — covering stock management, commercial planning, customer analytics, and KPI reporting.

Built to demonstrate skills for a **Senior Data Analyst (Retail)** role:
- Commercial planning & promotional scheme analysis
- Stock management & inventory control
- Dashboard & reporting tools
- Root-cause analysis of margin gaps & slow movers
- Demand forecasting for material planning

---

## Dataset

Synthetic but realistic: 20 stores, 76 SKUs across 5 categories, 800 customers, 25,000 orders (2024–2025).

| File | Rows | Description |
|------|------|-------------|
| `stores.csv` | 20 | Store master — region, type, floor area |
| `products.csv` | 76 | SKU master — category, price, cost, shelf life |
| `customers.csv` | 800 | Customer master — segment, district, loyalty |
| `promotions.csv` | 20 | Promotion calendar — discount rate, dates |
| `orders.csv` | 25,000 | Order header — channel, payment, status |
| `order_items.csv` | ~65,000 | Line items — quantity, price, discount |
| `inventory_snapshot.csv` | 1,520 | Latest stock snapshot — on-hand, on-order |

Regenerate with:
```bash
python data/generate_data.py
```

---

## Structure

```
├── data/
│   ├── generate_data.py       # Fake data generator
│   ├── raw/                   # Generated CSVs (source of truth)
│   └── processed/             # Analysis outputs
│
├── sql/
│   ├── schema/
│   │   └── star_schema.sql    # Dimensional model DDL (SQL Server / PG)
│   ├── analytics/
│   │   ├── rfm_analysis.sql        # RFM scoring & segment labels
│   │   ├── kpi_dashboard.sql       # Revenue, margin, store, promo KPIs
│   │   ├── cohort_retention.sql    # Cohort × month retention matrix
│   │   └── demand_forecast_features.sql  # Weekly lag & rolling features
│   └── rls/
│       └── row_level_security.sql  # SQL Server RLS + Power BI DAX roles
│
├── dbt_project/
│   ├── models/
│   │   ├── staging/           # stg_orders, stg_customers, stg_products …
│   │   └── marts/             # mart_rfm_segments, mart_stock_health, mart_sales_monthly
│   ├── tests/                 # Data quality assertions
│   ├── dbt_project.yml
│   └── profiles.yml.example   # DuckDB (dev) / Postgres (prod)
│
├── notebooks/
│   ├── 01_rfm_segmentation.ipynb    # RFM scoring + Plotly charts
│   ├── 02_stock_management.ipynb    # Inventory health heatmap & OOS list
│   ├── 03_promotion_analysis.ipynb  # Promo efficiency scatter + daily revenue
│   └── 04_kpi_dashboard.ipynb       # Revenue trend, store scorecard, margin waterfall
│
└── src/
    ├── rfm_segmentation.py    # Standalone RFM script → data/processed/
    ├── churn_prediction.py    # Random Forest churn model + risk scoring
    ├── ab_testing.py          # Two-sample t-test framework for campaigns
    ├── demand_forecast.py     # LightGBM weekly demand forecast
    └── stock_analysis.py      # Inventory health + replenishment report
```

---

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Generate fake data
python data/generate_data.py

# Run analyses
python src/rfm_segmentation.py
python src/stock_analysis.py
python src/ab_testing.py --promo PR008
python src/churn_prediction.py
python src/demand_forecast.py

# dbt (DuckDB)
cd dbt_project
cp profiles.yml.example ~/.dbt/profiles.yml   # edit path if needed
dbt run
dbt test
```

---

## Key Analyses

### RFM Customer Segmentation
Scores all customers on Recency, Frequency, and Monetary value using quintile scoring. Outputs 8 named segments (Champions → Lost/Hibernating) used for campaign targeting.

### Stock Management & Inventory Health
Classifies every SKU×store combination as: Healthy / Below Reorder / Critical Low / Out of Stock / Slow Mover. Computes days-cover from 90-day sales velocity. Prioritised replenishment list exported automatically.

### Promotional Analysis & A/B Testing
Measures incremental revenue uplift and margin impact for each campaign using Welch's t-test. Produces a go/no-go recommendation with 95% confidence interval.

### Demand Forecasting
Weekly unit-level forecast using LightGBM with lag features (1w, 2w, 4w, 52w), rolling averages, and calendar signals (Tet, Q4). Falls back to rolling-mean for low-volume SKUs.

### KPI Dashboard (Notebooks)
- Monthly revenue & margin trend with MoM growth
- Store performance scorecard (revenue per sqm, margin %)
- Margin gap waterfall by category (QoQ / YoY)
- Channel mix trend (In-Store / Online / App)

### Star Schema & dbt
Full dimensional model (dim_customer, dim_product, dim_store, dim_date, fct_sales, fct_inventory_snapshot) with dbt staging, intermediate, and mart layers. Data quality tests on every source table.

### Row-Level Security
SQL Server RLS predicate + Power BI DAX roles restricting store visibility by region — aligned to analyst territory assignments.

---

## Stack
Python · Pandas · Scikit-learn · Plotly · dbt · DuckDB · SQL Server · PostgreSQL · Power BI (DAX / RLS reference)
