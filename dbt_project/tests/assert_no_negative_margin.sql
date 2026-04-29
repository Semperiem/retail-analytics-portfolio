-- Test: no completed order line should have a negative margin
-- (would indicate cost data quality issue)
select
    item_id,
    order_id,
    line_total_vnd,
    unit_price_vnd
from {{ ref('stg_order_items') }}
where line_total_vnd < 0
  and status = 'completed'
