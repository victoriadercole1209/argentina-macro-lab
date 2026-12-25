{{ config(materialized='view') }}

select
    cast(fecha as date) as fecha,
    cast(valor as double) as reservas_usd_millones,
    cast(series_id as integer) as series_id
from read_parquet('../data/bronze/bcra/reservas/*.parquet')
where fecha is not null
  and valor is not null