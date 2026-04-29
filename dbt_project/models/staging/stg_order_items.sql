with source as (
    select * from {{ source('raw', 'order_items') }}
),

renamed as (
    select
        item_id,
        order_id,
        product_id,
        store_id,
        cast(order_date as date)           as order_date,
        category,
        cast(quantity as integer)          as quantity,
        cast(unit_price_vnd as bigint)     as unit_price_vnd,
        cast(discount_amount_vnd as bigint) as discount_amount_vnd,
        cast(line_total_vnd as bigint)     as line_total_vnd,
        nullif(promo_id, '')               as promo_id,
        lower(trim(status))                as status
    from source
    where status != 'cancelled'
)

select * from renamed
