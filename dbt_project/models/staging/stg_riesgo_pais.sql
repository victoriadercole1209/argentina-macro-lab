{{ config(materialized='view') }}

with raw as (
    select
        *,
        filename,
        row_number() over (
            partition by cast(fecha as date)
            order by filename desc
        ) as rn
    from read_parquet('../data/bronze/argentinadatos/riesgo_pais/*.parquet', filename=true)
)

select
    cast(fecha as date) as fecha,
    cast(valor as double) as riesgo_pais_puntos
from raw
where rn = 1
  and fecha is not null
  and valor is not null