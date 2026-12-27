with fonte as (

    select * from {{ source('bronze', 'despesas') }}

),

tipada as (

    select
        cast(deputadoId as bigint)                        as deputado_id,
        cast(ano as int)                                  as ano,
        cast(mes as int)                                  as mes,
        trim(tipoDespesa)                                 as tipo_despesa,
        cast(codDocumento as bigint)                      as cod_documento,
        trim(tipoDocumento)                               as tipo_documento,
        trim(numDocumento)                                as num_documento,
        cast(dataDocumento as date)                       as data_documento,
        trim(nomeFornecedor)                              as nome_fornecedor,
        regexp_replace(cnpjCpfFornecedor, '[^0-9]', '')   as cnpj_cpf_fornecedor,
        cast(valorDocumento as decimal(18, 2))            as valor_documento,
        cast(valorGlosa as decimal(18, 2))                as valor_glosa,
        -- a API inverte o sinal de valorLiquido em boa parte das linhas; o sinal
        -- confiável é o de valorDocumento (negativo = estorno/cancelamento)
        cast(
            case when valorDocumento < 0 then -abs(valorLiquido) else abs(valorLiquido) end
            as decimal(18, 2)
        )                                                 as valor_liquido,
        cast(parcela as int)                              as parcela,
        _ingested_at
    from fonte

),

com_chave as (

    -- codDocumento pode vir 0/nulo; a chave combina os campos que identificam a despesa
    select
        md5(concat_ws('|',
            cast(deputado_id as string),
            cast(cod_documento as string),
            coalesce(num_documento, ''),
            cast(data_documento as string),
            coalesce(cnpj_cpf_fornecedor, ''),
            coalesce(tipo_despesa, ''),
            cast(valor_liquido as string),
            cast(parcela as string)
        )) as despesa_id,
        *
    from tipada

),

deduplicada as (

    select
        *,
        row_number() over (partition by despesa_id order by _ingested_at desc) as rn
    from com_chave

)

select * except (rn)
from deduplicada
where rn = 1
