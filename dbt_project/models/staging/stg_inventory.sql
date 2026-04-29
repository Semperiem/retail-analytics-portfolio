with source as (
    select * from {{ source('raw', 'inventory_snapshot') }}
),

renamed as (
    select
        cast(snapshot_date as date)         as snapshot_date,
        store_id,
        product_id,
        cast(on_hand_units as integer)      as on_hand_units,
        cast(on_order_units as integer)     as on_order_units,
        cast(days_cover as double)          as days_cover,
        cast(reorder_point as integer)      as reorder_point,
        cast(min_stock_level as integer)    as min_stock_level,
        cast(stock_value_vnd as bigint)     as stock_value_vnd,
        cast(is_below_reorder as boolean)   as is_below_reorder,
        cast(is_out_of_stock as boolean)    as is_out_of_stock
    from source
)

select * from renamed
