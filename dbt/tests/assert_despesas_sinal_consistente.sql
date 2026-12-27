-- valor_liquido deve ter o mesmo sinal de valor_documento (ou ser zero)
select
    despesa_id,
    valor_documento,
    valor_liquido
from {{ ref('fct_despesas') }}
where valor_documento * valor_liquido < 0
