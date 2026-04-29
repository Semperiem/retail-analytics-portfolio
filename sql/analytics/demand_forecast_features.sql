-- ============================================================
-- Demand Forecasting — Feature Engineering
-- Builds a weekly sales table with lag features, rolling
-- averages, and calendar flags used as input to the Python
-- forecasting model (see src/demand_forecast.py).
-- ============================================================

WITH weekly_sales AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        st.store_id,
        st.store_name,
        st.region,
        DATEPART(YEAR,  d.full_date)                    AS year_num,
        DATEPART(ISO_WEEK, d.full_date)                 AS iso_week,
        -- Week start (Monday)
        DATEADD(DAY, 1 - DATEPART(WEEKDAY, d.full_date), d.full_date) AS week_start_date,
        SUM(s.quantity)                                 AS units_sold,
        SUM(s.net_amount_vnd)                           AS net_revenue_vnd,
        COUNT(DISTINCT s.order_id)                      AS order_count,
        MAX(CAST(pr.promo_key AS INT) )                AS had_promotion   -- 1 if any promo active
    FROM fct_sales      s
    JOIN dim_date       d  ON s.date_key    = d.date_key
    JOIN dim_product    p  ON s.product_key = p.product_key
    JOIN dim_store      st ON s.store_key   = st.store_key
    LEFT JOIN dim_promotion pr ON s.promo_key = pr.promo_key
    WHERE s.order_status = 'completed'
    GROUP BY
        p.product_id, p.product_name, p.category,
        st.store_id, st.store_name, st.region,
        DATEPART(YEAR, d.full_date),
        DATEPART(ISO_WEEK, d.full_date),
        DATEADD(DAY, 1 - DATEPART(WEEKDAY, d.full_date), d.full_date)
),

feature_table AS (
    SELECT
        *,
        DATEPART(MONTH, week_start_date)                AS month_num,
        DATEPART(QUARTER, week_start_date)              AS quarter_num,

        -- Is this a Tet / holiday period?
        CASE WHEN month_num IN (1, 2)  THEN 1 ELSE 0 END AS is_tet_season,
        CASE WHEN month_num IN (11,12) THEN 1 ELSE 0 END AS is_q4_season,

        -- Lag features (same product × store)
        LAG(units_sold, 1) OVER (
            PARTITION BY product_id, store_id ORDER BY week_start_date
        ) AS lag_1w_units,
        LAG(units_sold, 2) OVER (
            PARTITION BY product_id, store_id ORDER BY week_start_date
        ) AS lag_2w_units,
        LAG(units_sold, 4) OVER (
            PARTITION BY product_id, store_id ORDER BY week_start_date
        ) AS lag_4w_units,
        LAG(units_sold, 52) OVER (
            PARTITION BY product_id, store_id ORDER BY week_start_date
        ) AS lag_52w_units,   -- same week prior year

        -- Rolling averages
        AVG(CAST(units_sold AS FLOAT)) OVER (
            PARTITION BY product_id, store_id
            ORDER BY week_start_date
            ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
        ) AS rolling_4w_avg_units,

        AVG(CAST(units_sold AS FLOAT)) OVER (
            PARTITION BY product_id, store_id
            ORDER BY week_start_date
            ROWS BETWEEN 11 PRECEDING AND 1 PRECEDING
        ) AS rolling_12w_avg_units,

        -- Week-over-week growth
        ROUND(
            100.0 * (units_sold - LAG(units_sold, 1) OVER (
                PARTITION BY product_id, store_id ORDER BY week_start_date))
            / NULLIF(LAG(units_sold, 1) OVER (
                PARTITION BY product_id, store_id ORDER BY week_start_date), 0),
            2
        ) AS wow_growth_pct
    FROM weekly_sales
)

SELECT *
FROM feature_table
WHERE lag_1w_units IS NOT NULL   -- drop first rows without full lag history
ORDER BY product_id, store_id, week_start_date;
