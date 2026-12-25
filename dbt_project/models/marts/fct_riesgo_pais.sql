{{ config(materialized='table') }}

select
    cast(fecha as date) as fecha,
    round(cast(riesgo_pais_puntos as double), 1) as riesgo_pais_puntos
from {{ ref('stg_riesgo_pais') }}
where fecha is not null
  and riesgo_pais_puntos is not null
order by fecha