{{
    config(
        materialized='incremental',
        unique_key='despesa_id',
        incremental_strategy='merge'
    )
}}

select
    d.despesa_id,
    d.deputado_id,
    md5(d.cnpj_cpf_fornecedor)                          as fornecedor_id,
    md5(d.tipo_despesa)                                 as tipo_despesa_id,
    cast(date_format(d.data_documento, 'yyyyMMdd') as int) as data_id,
    d.ano,
    d.mes,
    d.num_documento,
    d.valor_documento,
    d.valor_glosa,
    d.valor_liquido,
    d._ingested_at
from {{ ref('stg_despesas') }} d

{% if is_incremental() %}
where d._ingested_at > (select coalesce(max(_ingested_at), timestamp'1900-01-01') from {{ this }})
{% endif %}
