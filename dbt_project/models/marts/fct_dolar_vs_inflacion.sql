{{ config(materialized='table') }}

with dolares_mensual as (
    select
        date_trunc('month', fecha) as mes,
        tipo_dolar,
        avg(venta) as cotizacion_promedio,
        count(*) as dias_con_dato
    from {{ ref('stg_dolares') }}
    where tipo_dolar is not null
    group by 1, 2
),

inflacion_mensual as (
    select
        date_trunc('month', fecha) as mes,
        avg(inflacion_pct) as inflacion_mensual_pct
    from {{ ref('stg_inflacion') }}
    group by 1
),

dolares_con_var as (
    select
        mes,
        tipo_dolar,
        cotizacion_promedio,
        dias_con_dato,
        round(
            (cotizacion_promedio / lag(cotizacion_promedio)
                over (partition by tipo_dolar order by mes) - 1) * 100,
            2
        ) as var_dolar_mensual_pct
    from dolares_mensual
)

select
    d.mes,
    d.tipo_dolar,
    round(d.cotizacion_promedio, 2) as cotizacion_promedio,
    d.dias_con_dato,
    d.var_dolar_mensual_pct,
    round(i.inflacion_mensual_pct, 2) as inflacion_mensual_pct,
    round(d.var_dolar_mensual_pct - i.inflacion_mensual_pct, 2) as rendimiento_real_pct
from dolares_con_var d
left join inflacion_mensual i on d.mes = i.mes
order by d.mes, d.tipo_dolar