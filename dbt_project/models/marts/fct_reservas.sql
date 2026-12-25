{{ config(materialized='table') }}

select
    cast(fecha as date) as fecha,
    round(cast(reservas_usd_millones as double), 1) as reservas_usd_millones
from {{ ref('stg_reservas') }}
where fecha is not null
  and reservas_usd_millones is not null
order by fecha