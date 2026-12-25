{{ config(materialized='table') }}

with monthly as (
    select
        date_trunc('month', fecha) as mes,
        tipo_dolar,
        avg(venta) as cotizacion
    from {{ ref('stg_dolares') }}
    where tipo_dolar is not null
    group by 1, 2
),

pivoted as (
    select
        mes,
        max(case when tipo_dolar = 'oficial' then cotizacion end) as oficial,
        max(case when tipo_dolar = 'blue' then cotizacion end) as blue,
        max(case when tipo_dolar = 'mep' then cotizacion end) as mep,
        max(case when tipo_dolar = 'ccl' then cotizacion end) as ccl
    from monthly
    group by 1
)

select
    mes,
    round(oficial, 2) as oficial,
    round(blue, 2) as blue,
    round(mep, 2) as mep,
    round(ccl, 2) as ccl,
    round((blue / oficial - 1) * 100, 2) as brecha_blue_oficial_pct,
    round((mep / oficial - 1) * 100, 2) as brecha_mep_oficial_pct,
    round((ccl / oficial - 1) * 100, 2) as brecha_ccl_oficial_pct
from pivoted
order by mes