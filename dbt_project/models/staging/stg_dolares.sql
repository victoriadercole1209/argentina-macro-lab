{{ config(materialized='view') }}

with raw as (
    select
        *,
        filename,
        row_number() over (
            partition by cast(fecha as date), lower(trim(casa))
            order by filename desc
        ) as rn
    from read_parquet('../data/bronze/argentinadatos/dolares/*.parquet', filename=true)
)

select
    cast(fecha as date) as fecha,
    lower(trim(casa)) as casa_raw,
    case
        when lower(trim(casa)) = 'oficial' then 'oficial'
        when lower(trim(casa)) = 'blue' then 'blue'
        when lower(trim(casa)) in ('bolsa', 'mep') then 'mep'
        when lower(trim(casa)) in ('contadoconliqui', 'ccl') then 'ccl'
        else null
    end as tipo_dolar,
    cast(compra as double) as compra,
    cast(venta as double) as venta
from raw
where rn = 1
  and fecha is not null
  and venta is not null