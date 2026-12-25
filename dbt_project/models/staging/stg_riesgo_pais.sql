{{ config(materialized='view') }}

select
    cast(fecha as date) as fecha,
    cast(valor as double) as riesgo_pais_puntos
from read_parquet('../data/bronze/argentinadatos/riesgo_pais/*.parquet')
where fecha is not null
  and valor is not null