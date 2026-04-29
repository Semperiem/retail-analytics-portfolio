with source as (
    select * from {{ source('raw', 'products') }}
),

renamed as (
    select
        product_id,
        product_name,
        category,
        cast(base_price_vnd as bigint) as base_price_vnd,
        cast(cost_price_vnd as bigint) as cost_price_vnd,
        round(
            (cast(base_price_vnd as double) - cast(cost_price_vnd as double))
            / cast(base_price_vnd as double) * 100, 2
        )                              as margin_pct,
        unit,
        cast(shelf_life_days as integer)   as shelf_life_days,
        cast(is_active as boolean)         as is_active,
        cast(min_stock_level as integer)   as min_stock_level,
        cast(reorder_point as integer)     as reorder_point
    from source
    where is_active = 1
)

select * from renamed
