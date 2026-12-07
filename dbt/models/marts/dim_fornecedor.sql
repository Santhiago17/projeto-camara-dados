with fornecedores as (

    select
        cnpj_cpf_fornecedor,
        nome_fornecedor,
        row_number() over (
            partition by cnpj_cpf_fornecedor
            order by _ingested_at desc
        ) as rn
    from {{ ref('stg_despesas') }}
    where cnpj_cpf_fornecedor is not null
      and cnpj_cpf_fornecedor <> ''

)

select
    md5(cnpj_cpf_fornecedor) as fornecedor_id,
    cnpj_cpf_fornecedor,
    nome_fornecedor,
    case length(cnpj_cpf_fornecedor)
        when 14 then 'PJ'
        when 11 then 'PF'
        else 'INDEFINIDO'
    end as tipo_pessoa
from fornecedores
where rn = 1
