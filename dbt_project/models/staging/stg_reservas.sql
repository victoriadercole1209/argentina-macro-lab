{{ config(materialized='view') }}

with raw as (
    select
        *,
        filename,
        row_number() over (
            partition by cast(fecha as date), cast(series_id as integer)
            order by filename desc
        ) as rn
    from read_parquet('../data/bronze/bcra/reservas/*.parquet', filename=true)
)

select
    cast(fecha as date) as fecha,
    cast(valor as double) as reservas_usd_millones,
    cast(series_id as integer) as series_id
from raw
where rn = 1
  and fecha is not null
  and valor is not null