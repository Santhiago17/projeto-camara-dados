select
    dd.ano_mes,
    dp.sigla                       as partido,
    dep.uf,
    count(*)                       as qtd_despesas,
    sum(f.valor_liquido)           as valor_liquido_total
from {{ ref('fct_despesas') }} f
join {{ ref('dim_deputado') }} dep on f.deputado_id = dep.deputado_id
left join {{ ref('dim_partido') }} dp on dep.partido_id = dp.partido_id
join {{ ref('dim_data') }} dd on f.data_id = dd.data_id
group by dd.ano_mes, dp.sigla, dep.uf
