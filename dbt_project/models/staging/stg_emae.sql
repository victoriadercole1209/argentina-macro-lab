{{ config(materialized='view') }}

select
    cast(fecha as date) as fecha,
    cast(valor as double) as emae_indice
from read_parquet('../data/bronze/datos_gob_ar/emae/*.parquet')
where fecha is not null
  and valor is not null