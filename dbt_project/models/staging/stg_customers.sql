with source as (
    select * from {{ source('raw', 'customers') }}
),

renamed as (
    select
        customer_id,
        full_name,
        upper(gender)                  as gender,
        cast(birth_date as date)       as birth_date,
        email,
        phone,
        city,
        district,
        customer_segment               as segment,
        cast(registration_date as date) as registration_date,
        cast(loyalty_points as integer) as loyalty_points,
        cast(is_active as boolean)     as is_active,

        -- derived age band
        case
            when date_diff('year', cast(birth_date as date), current_date) < 26 then '18-25'
            when date_diff('year', cast(birth_date as date), current_date) < 36 then '26-35'
            when date_diff('year', cast(birth_date as date), current_date) < 46 then '36-45'
            when date_diff('year', cast(birth_date as date), current_date) < 56 then '46-55'
            else '55+'
        end                            as age_band

    from source
    where is_active = 1
)

select * from renamed
