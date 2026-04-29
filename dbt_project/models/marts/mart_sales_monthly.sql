{{
  config(
    materialized = 'table',
    tags = ['sales', 'finance']
  )
}}

with base as (
    select
        strftime(o.order_date, '%Y-%m')     as year_month,
        date_trunc('month', o.order_date)   as month_start,
        p.category,
        s.region,
        s.store_type,
        oi.quantity,
        oi.unit_price_vnd,
        oi.discount_amount_vnd,
        oi.line_total_vnd                   as net_revenue_vnd,
        oi.line_total_vnd - (p.cost_price_vnd * oi.quantity) as gross_margin_vnd,
        o.channel,
        o.payment_method,
        nullif(oi.promo_id, '')             as promo_id
    from {{ ref('stg_order_items') }}  oi
    join {{ ref('stg_orders') }}        o  on oi.order_id  = o.order_id
    join {{ ref('stg_products') }}      p  on oi.product_id = p.product_id
    join {{ source('raw', 'stores') }}  s  on o.store_id   = s.store_id
    where o.status = 'completed'
)

select
    year_month,
    month_start,
    category,
    region,
    store_type,
    channel,
    count(*)                                        as line_count,
    sum(quantity)                                   as units_sold,
    sum(net_revenue_vnd)                            as net_revenue_vnd,
    sum(discount_amount_vnd)                        as discount_vnd,
    sum(gross_margin_vnd)                           as gross_margin_vnd,
    round(sum(gross_margin_vnd) * 100.0
        / nullif(sum(net_revenue_vnd), 0), 2)       as margin_pct,
    round(sum(discount_amount_vnd) * 100.0
        / nullif(sum(net_revenue_vnd) + sum(discount_amount_vnd), 0), 2) as discount_rate_pct,
    count(case when promo_id is not null then 1 end) as promo_line_count,

    -- Period-over-period (window function — requires mart to be a table)
    lag(sum(net_revenue_vnd)) over (
        partition by category, region
        order by year_month
    )                                               as prev_month_revenue,

    round(
        (sum(net_revenue_vnd)
         - lag(sum(net_revenue_vnd)) over (partition by category, region order by year_month))
        * 100.0
        / nullif(lag(sum(net_revenue_vnd)) over (partition by category, region order by year_month), 0),
        2
    )                                               as mom_growth_pct

from base
group by year_month, month_start, category, region, store_type, channel
order by year_month, category, region
