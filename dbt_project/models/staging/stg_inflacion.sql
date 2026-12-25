{{ config(materialized='view') }}

select
    cast(fecha as date) as fecha,
    cast(valor as double) as inflacion_pct
from read_parquet('../data/bronze/argentinadatos/inflacion/*.parquet')
where fecha is not null
  and valor is not null
  and cast(fecha as date) >= date '2011-01-01'
