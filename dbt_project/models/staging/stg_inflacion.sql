{{ config(materialized='view') }}

with raw as (
    select
        *,
        filename,
        row_number() over (
            partition by cast(fecha as date)
            order by filename desc
        ) as rn
    from read_parquet('../data/bronze/argentinadatos/inflacion/*.parquet', filename=true)
)

select
    cast(fecha as date) as fecha,
    cast(valor as double) as inflacion_pct
from raw
where rn = 1
  and fecha is not null
  and valor is not null
  and cast(fecha as date) >= date '2011-01-01'