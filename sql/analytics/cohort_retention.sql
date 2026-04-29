-- ============================================================
-- Cohort Retention Analysis
-- Tracks the % of customers who make a repeat purchase in
-- each month following their first-ever transaction.
-- Used to diagnose churn and evaluate loyalty programme impact.
-- ============================================================

WITH first_purchase AS (
    -- Identify each customer's acquisition cohort (year_month of first order)
    SELECT
        s.customer_key,
        MIN(d.year_month)  AS cohort_month,
        MIN(d.full_date)   AS first_purchase_date
    FROM fct_sales  s
    JOIN dim_date   d ON s.date_key = d.date_key
    WHERE s.order_status = 'completed'
    GROUP BY s.customer_key
),

customer_activity AS (
    -- All (customer, year_month) pairs where the customer transacted
    SELECT DISTINCT
        s.customer_key,
        d.year_month   AS activity_month
    FROM fct_sales  s
    JOIN dim_date   d ON s.date_key = d.date_key
    WHERE s.order_status = 'completed'
),

cohort_data AS (
    SELECT
        fp.customer_key,
        fp.cohort_month,
        ca.activity_month,
        -- Months since acquisition (0 = acquisition month)
        DATEDIFF(MONTH,
            CAST(fp.cohort_month + '-01' AS DATE),
            CAST(ca.activity_month + '-01' AS DATE)
        ) AS month_number
    FROM first_purchase   fp
    JOIN customer_activity ca ON fp.customer_key = ca.customer_key
),

cohort_size AS (
    SELECT cohort_month, COUNT(DISTINCT customer_key) AS cohort_customers
    FROM first_purchase
    GROUP BY cohort_month
),

retention_matrix AS (
    SELECT
        cd.cohort_month,
        cd.month_number,
        COUNT(DISTINCT cd.customer_key) AS active_customers
    FROM cohort_data cd
    GROUP BY cd.cohort_month, cd.month_number
)

SELECT
    rm.cohort_month,
    cs.cohort_customers,
    rm.month_number,
    rm.active_customers,
    ROUND(100.0 * rm.active_customers / cs.cohort_customers, 1) AS retention_pct
FROM retention_matrix  rm
JOIN cohort_size       cs ON rm.cohort_month = cs.cohort_month
WHERE rm.month_number <= 12      -- show first 12 months of retention
ORDER BY rm.cohort_month, rm.month_number;


-- ─── Pivot view (useful for Power BI matrix visual) ──────────
-- Pivots month_number 0-12 into columns
SELECT
    cohort_month,
    cohort_customers,
    MAX(CASE WHEN month_number = 0  THEN retention_pct END) AS "M0",
    MAX(CASE WHEN month_number = 1  THEN retention_pct END) AS "M1",
    MAX(CASE WHEN month_number = 2  THEN retention_pct END) AS "M2",
    MAX(CASE WHEN month_number = 3  THEN retention_pct END) AS "M3",
    MAX(CASE WHEN month_number = 4  THEN retention_pct END) AS "M4",
    MAX(CASE WHEN month_number = 5  THEN retention_pct END) AS "M5",
    MAX(CASE WHEN month_number = 6  THEN retention_pct END) AS "M6",
    MAX(CASE WHEN month_number = 9  THEN retention_pct END) AS "M9",
    MAX(CASE WHEN month_number = 12 THEN retention_pct END) AS "M12"
FROM (
    SELECT
        rm.cohort_month,
        cs.cohort_customers,
        rm.month_number,
        ROUND(100.0 * rm.active_customers / cs.cohort_customers, 1) AS retention_pct
    FROM retention_matrix  rm
    JOIN cohort_size       cs ON rm.cohort_month = cs.cohort_month
) base
GROUP BY cohort_month, cohort_customers
ORDER BY cohort_month;
