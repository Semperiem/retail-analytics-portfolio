-- Test: each store × product combination should appear exactly once
-- in the latest inventory snapshot
select
    store_id,
    product_id,
    count(*) as row_count
from {{ ref('stg_inventory') }}
where snapshot_date = (select max(snapshot_date) from {{ ref('stg_inventory') }})
group by store_id, product_id
having count(*) > 1
