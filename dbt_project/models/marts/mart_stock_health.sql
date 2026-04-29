{{
  config(
    materialized = 'table',
    tags = ['inventory', 'stock']
  )
}}

with latest_snapshot as (
    select *
    from {{ ref('stg_inventory') }}
    where snapshot_date = (select max(snapshot_date) from {{ ref('stg_inventory') }})
),

sales_velocity_90d as (
    select
        oi.product_id,
        o.store_id,
        round(sum(oi.quantity) / 90.0, 2)   as daily_units_sold
    from {{ ref('stg_order_items') }}  oi
    join {{ ref('stg_orders') }}        o  on oi.order_id = o.order_id
    where o.status    = 'completed'
      and o.order_date >= current_date - interval '90 days'
    group by oi.product_id, o.store_id
),

joined as (
    select
        inv.snapshot_date,
        inv.store_id,
        inv.product_id,
        p.product_name,
        p.category,
        p.base_price_vnd,
        p.cost_price_vnd,
        p.shelf_life_days,
        inv.on_hand_units,
        inv.on_order_units,
        inv.reorder_point,
        inv.min_stock_level,
        inv.stock_value_vnd,
        coalesce(sv.daily_units_sold, 0)     as daily_units_sold_90d,
        case
            when coalesce(sv.daily_units_sold, 0) > 0
            then round(inv.on_hand_units / sv.daily_units_sold, 1)
            else null
        end                                  as computed_days_cover,
        case
            when inv.on_hand_units = 0
                then 'Out of Stock'
            when inv.on_hand_units < inv.min_stock_level
                then 'Critical Low'
            when inv.on_hand_units < inv.reorder_point
                then 'Below Reorder'
            when coalesce(sv.daily_units_sold, 0) < 0.1
             and inv.on_hand_units > inv.reorder_point * 3
                then 'Slow Mover / Excess'
            else 'Healthy'
        end                                  as stock_status
    from latest_snapshot           inv
    join {{ ref('stg_products') }}  p   on inv.product_id = p.product_id
    left join sales_velocity_90d   sv  on inv.product_id  = sv.product_id
                                      and inv.store_id    = sv.store_id
)

select * from joined
order by
    case stock_status
        when 'Out of Stock'       then 1
        when 'Critical Low'       then 2
        when 'Below Reorder'      then 3
        when 'Slow Mover / Excess' then 4
        else 5
    end,
    store_id,
    category
