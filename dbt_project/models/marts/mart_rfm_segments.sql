{{
  config(
    materialized = 'table',
    tags = ['rfm', 'customer']
  )
}}

with customer_metrics as (
    select
        oi.order_id,
        o.customer_id,
        o.order_date,
        oi.line_total_vnd
    from {{ ref('stg_order_items') }}  oi
    join {{ ref('stg_orders') }}        o  on oi.order_id = o.order_id
    where o.status = 'completed'
),

aggregated as (
    select
        customer_id,
        max(order_date)                                       as last_order_date,
        count(distinct order_id)                              as frequency,
        sum(line_total_vnd)                                   as monetary_vnd,
        date_diff('day', max(order_date), current_date)       as recency_days
    from customer_metrics
    group by customer_id
),

scored as (
    select
        *,
        ntile(5) over (order by recency_days desc)  as r_score,
        ntile(5) over (order by frequency asc)      as f_score,
        ntile(5) over (order by monetary_vnd asc)   as m_score
    from aggregated
),

labelled as (
    select
        *,
        r_score || f_score || m_score                   as rfm_code,
        round((r_score + f_score + m_score) / 3.0, 2)  as rfm_avg_score,
        case
            when r_score >= 4 and f_score >= 4 and m_score >= 4 then 'Champions'
            when r_score >= 3 and f_score >= 3                   then 'Loyal Customers'
            when r_score >= 4 and f_score <= 2                   then 'Recent Customers'
            when r_score >= 3 and m_score >= 3                   then 'Potential Loyalists'
            when r_score <= 2 and f_score >= 3 and m_score >= 3  then 'At Risk'
            when r_score <= 2 and f_score >= 4 and m_score >= 4  then 'Cannot Lose Them'
            when r_score <= 2 and f_score <= 2 and m_score <= 2  then 'Lost / Hibernating'
            when r_score = 3  and f_score <= 3 and m_score <= 3  then 'About to Sleep'
            else 'Needs Attention'
        end                                             as rfm_label
    from scored
)

select
    l.*,
    c.full_name,
    c.gender,
    c.age_band,
    c.district,
    c.segment       as crm_segment
from labelled              l
join {{ ref('stg_customers') }} c on l.customer_id = c.customer_id
