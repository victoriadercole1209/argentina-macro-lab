{{ config(materialized='table') }}

select
    date_trunc('month', fecha) as mes,
    round(avg(cast(emae_indice as double)), 2) as emae_indice
from {{ ref('stg_emae') }}
where fecha is not null
  and emae_indice is not null
group by 1
order by 1