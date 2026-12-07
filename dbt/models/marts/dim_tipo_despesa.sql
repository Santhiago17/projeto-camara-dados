select
    md5(tipo_despesa) as tipo_despesa_id,
    tipo_despesa
from (
    select distinct tipo_despesa
    from {{ ref('stg_despesas') }}
    where tipo_despesa is not null
)
