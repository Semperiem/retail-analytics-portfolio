-- Staging: orders — cast types, rename for consistency, exclude cancelled
with source as (
    select * from {{ source('raw', 'orders') }}
),

renamed as (
    select
        order_id,
        customer_id,
        store_id,
        cast(order_date as date)      as order_date,
        order_month,
        channel,
        payment_method,
        cast(gross_amount_vnd as bigint) as gross_amount_vnd,
        cast(discount_amount_vnd as bigint) as discount_amount_vnd,
        cast(net_amount_vnd as bigint)   as net_amount_vnd,
        cast(item_count as integer)      as item_count,
        lower(trim(status))              as status
    from source
    where status != 'cancelled'
)

select * from renamed
