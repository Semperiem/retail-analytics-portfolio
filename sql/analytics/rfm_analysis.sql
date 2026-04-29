-- ============================================================
-- RFM Customer Segmentation
-- Recency / Frequency / Monetary scoring for loyalty targeting.
-- Reference date: first day of current month (parameterisable).
-- ============================================================

DECLARE @ref_date DATE = DATEADD(DAY, 1, EOMONTH(GETDATE(), -1));  -- e.g. 2026-04-01

WITH customer_metrics AS (
    SELECT
        s.customer_key,
        c.customer_id,
        c.full_name,
        c.customer_segment,
        c.district,

        -- Recency: days since last purchase
        DATEDIFF(DAY, MAX(d.full_date), @ref_date)          AS recency_days,

        -- Frequency: number of distinct orders (completed only)
        COUNT(DISTINCT s.order_id)                           AS frequency,

        -- Monetary: total net spend (VND, completed orders)
        SUM(s.net_amount_vnd)                                AS monetary_vnd

    FROM fct_sales            s
    JOIN dim_date             d ON s.date_key     = d.date_key
    JOIN dim_customer         c ON s.customer_key = c.customer_key
    WHERE s.order_status = 'completed'
      AND c.is_current   = 1
    GROUP BY
        s.customer_key, c.customer_id, c.full_name,
        c.customer_segment, c.district
),

rfm_scores AS (
    SELECT
        *,
        -- Recency score: lower recency_days = better = higher score
        NTILE(5) OVER (ORDER BY recency_days DESC)   AS r_score,
        NTILE(5) OVER (ORDER BY frequency    ASC)    AS f_score,
        NTILE(5) OVER (ORDER BY monetary_vnd ASC)    AS m_score
    FROM customer_metrics
),

rfm_segments AS (
    SELECT
        *,
        CAST(r_score AS VARCHAR) + CAST(f_score AS VARCHAR) + CAST(m_score AS VARCHAR) AS rfm_code,

        -- Human-readable segment label
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3                   THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2                   THEN 'Recent Customers'
            WHEN r_score >= 3 AND f_score >= 1 AND m_score >= 3  THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1  AND m_score = 1   THEN 'New Customers'
            WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3  THEN 'At Risk'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4  THEN 'Cannot Lose Them'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2  THEN 'Lost / Hibernating'
            WHEN r_score = 3  AND f_score <= 3 AND m_score <= 3  THEN 'About to Sleep'
            ELSE 'Needs Attention'
        END AS rfm_label
    FROM rfm_scores
)

SELECT
    customer_id,
    full_name,
    customer_segment,
    district,
    recency_days,
    frequency,
    monetary_vnd,
    FORMAT(monetary_vnd, 'N0')                           AS monetary_formatted,
    r_score,
    f_score,
    m_score,
    CAST(r_score + f_score + m_score AS FLOAT) / 3       AS rfm_avg_score,
    rfm_code,
    rfm_label
FROM rfm_segments
ORDER BY rfm_avg_score DESC, monetary_vnd DESC;

-- ─── Summary by RFM segment ───────────────────────────────────
SELECT
    rfm_label,
    COUNT(*)                             AS customer_count,
    AVG(recency_days)                    AS avg_recency_days,
    AVG(frequency)                       AS avg_frequency,
    AVG(monetary_vnd)                    AS avg_monetary_vnd,
    SUM(monetary_vnd)                    AS total_revenue_vnd,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_customers
FROM rfm_segments
GROUP BY rfm_label
ORDER BY AVG(CAST(r_score + f_score + m_score AS FLOAT) / 3) DESC;
