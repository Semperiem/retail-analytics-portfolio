-- ============================================================
-- KPI Dashboard Queries
-- Powers the management reporting layer: revenue, margin,
-- basket size, stock health, and store performance.
-- ============================================================

-- ─── 1. Revenue & Margin — Month-over-Month ──────────────────
SELECT
    d.year_month,
    d.year_num,
    d.month_name,
    SUM(s.gross_amount_vnd)              AS gross_revenue_vnd,
    SUM(s.discount_amount_vnd)           AS total_discount_vnd,
    SUM(s.net_amount_vnd)                AS net_revenue_vnd,
    SUM(s.gross_margin_vnd)              AS gross_margin_vnd,
    ROUND(100.0 * SUM(s.gross_margin_vnd)
               / NULLIF(SUM(s.net_amount_vnd), 0), 2)  AS gross_margin_pct,
    COUNT(DISTINCT s.order_id)           AS order_count,
    COUNT(DISTINCT s.customer_key)       AS unique_customers,
    ROUND(SUM(s.net_amount_vnd) * 1.0
        / NULLIF(COUNT(DISTINCT s.order_id), 0), 0)    AS avg_basket_vnd,

    -- Month-over-month growth (net revenue)
    LAG(SUM(s.net_amount_vnd)) OVER (ORDER BY d.year_month) AS prev_month_revenue,
    ROUND(100.0 * (SUM(s.net_amount_vnd)
        - LAG(SUM(s.net_amount_vnd)) OVER (ORDER BY d.year_month))
        / NULLIF(LAG(SUM(s.net_amount_vnd)) OVER (ORDER BY d.year_month), 0), 1) AS mom_growth_pct
FROM fct_sales  s
JOIN dim_date   d ON s.date_key = d.date_key
WHERE s.order_status = 'completed'
GROUP BY d.year_month, d.year_num, d.month_name
ORDER BY d.year_month;


-- ─── 2. Store Performance Scorecard ──────────────────────────
SELECT
    st.store_id,
    st.store_name,
    st.region,
    st.store_type,
    COUNT(DISTINCT s.order_id)           AS total_orders,
    COUNT(DISTINCT s.customer_key)       AS unique_customers,
    SUM(s.net_amount_vnd)                AS net_revenue_vnd,
    SUM(s.gross_margin_vnd)              AS gross_margin_vnd,
    ROUND(100.0 * SUM(s.gross_margin_vnd)
               / NULLIF(SUM(s.net_amount_vnd), 0), 2)  AS margin_pct,
    ROUND(SUM(s.net_amount_vnd) * 1.0
        / NULLIF(COUNT(DISTINCT s.order_id), 0), 0)    AS avg_basket_vnd,
    ROUND(SUM(s.net_amount_vnd) * 1.0
        / NULLIF(st.floor_area_sqm, 0), 0)             AS revenue_per_sqm_vnd,
    -- Store rank by revenue
    RANK() OVER (ORDER BY SUM(s.net_amount_vnd) DESC)  AS revenue_rank
FROM fct_sales  s
JOIN dim_store  st ON s.store_key = st.store_key
JOIN dim_date   d  ON s.date_key  = d.date_key
WHERE s.order_status = 'completed'
  AND d.year_num = YEAR(GETDATE()) - 1   -- prior full year
GROUP BY st.store_id, st.store_name, st.region, st.store_type, st.floor_area_sqm
ORDER BY net_revenue_vnd DESC;


-- ─── 3. Category Performance — Revenue & Promotion Impact ────
SELECT
    p.category,
    COUNT(DISTINCT s.order_id)           AS order_count,
    SUM(s.quantity)                      AS units_sold,
    SUM(s.net_amount_vnd)                AS net_revenue_vnd,
    SUM(s.discount_amount_vnd)           AS total_discount_vnd,
    ROUND(100.0 * SUM(s.discount_amount_vnd)
               / NULLIF(SUM(s.gross_amount_vnd), 0), 2) AS discount_rate_pct,
    SUM(s.gross_margin_vnd)              AS gross_margin_vnd,
    ROUND(100.0 * SUM(s.gross_margin_vnd)
               / NULLIF(SUM(s.net_amount_vnd), 0), 2)   AS margin_pct,
    -- share of total revenue
    ROUND(100.0 * SUM(s.net_amount_vnd)
               / SUM(SUM(s.net_amount_vnd)) OVER (), 1) AS revenue_share_pct
FROM fct_sales   s
JOIN dim_product p ON s.product_key = p.product_key
WHERE s.order_status = 'completed'
GROUP BY p.category
ORDER BY net_revenue_vnd DESC;


-- ─── 4. Inventory Health — Out-of-Stock & Slow Movers ────────
WITH sales_velocity AS (
    SELECT
        s.product_key,
        s.store_key,
        ROUND(SUM(s.quantity) * 1.0 / 90, 2)  AS daily_units_sold_90d
    FROM fct_sales  s
    JOIN dim_date   d ON s.date_key = d.date_key
    WHERE s.order_status = 'completed'
      AND d.full_date >= DATEADD(DAY, -90, GETDATE())
    GROUP BY s.product_key, s.store_key
)
SELECT
    st.store_name,
    st.region,
    p.product_name,
    p.category,
    inv.on_hand_units,
    inv.on_order_units,
    inv.days_cover,
    inv.reorder_point,
    sv.daily_units_sold_90d,
    CASE
        WHEN inv.on_hand_units = 0                          THEN 'Out of Stock'
        WHEN inv.on_hand_units < inv.min_stock_level        THEN 'Critical Low'
        WHEN inv.on_hand_units < inv.reorder_point          THEN 'Below Reorder'
        WHEN sv.daily_units_sold_90d < 0.1
          AND inv.on_hand_units > inv.reorder_point * 3     THEN 'Slow Mover / Excess'
        ELSE 'Healthy'
    END                                                      AS stock_status,
    inv.stock_value_vnd
FROM fct_inventory_snapshot  inv
JOIN dim_store               st ON inv.store_key  = st.store_key
JOIN dim_product              p  ON inv.product_key = p.product_key
LEFT JOIN sales_velocity     sv  ON inv.product_key = sv.product_key
                                AND inv.store_key   = sv.store_key
WHERE inv.snapshot_date = (SELECT MAX(snapshot_date) FROM fct_inventory_snapshot)
  AND st.is_active = 1
ORDER BY
    CASE
        WHEN inv.on_hand_units = 0             THEN 1
        WHEN inv.on_hand_units < inv.min_stock_level THEN 2
        WHEN inv.on_hand_units < inv.reorder_point   THEN 3
        ELSE 4
    END,
    st.store_name,
    p.category;


-- ─── 5. Promotion Effectiveness ──────────────────────────────
SELECT
    pr.promo_name,
    pr.discount_rate,
    pr.start_date,
    pr.end_date,
    DATEDIFF(DAY, pr.start_date, pr.end_date) + 1  AS promo_days,
    COUNT(DISTINCT s.order_id)                      AS promo_orders,
    SUM(s.quantity)                                 AS units_sold,
    SUM(s.gross_amount_vnd)                         AS gross_revenue_vnd,
    SUM(s.discount_amount_vnd)                      AS discount_given_vnd,
    SUM(s.net_amount_vnd)                           AS net_revenue_vnd,
    SUM(s.gross_margin_vnd)                         AS gross_margin_vnd,
    ROUND(100.0 * SUM(s.gross_margin_vnd)
               / NULLIF(SUM(s.net_amount_vnd), 0), 2) AS margin_pct,
    ROUND(SUM(s.net_amount_vnd) * 1.0
        / NULLIF(DATEDIFF(DAY, pr.start_date, pr.end_date) + 1, 0), 0) AS revenue_per_day_vnd
FROM fct_sales    s
JOIN dim_promotion pr ON s.promo_key = pr.promo_key
WHERE s.order_status = 'completed'
GROUP BY
    pr.promo_name, pr.discount_rate, pr.start_date, pr.end_date
ORDER BY net_revenue_vnd DESC;
