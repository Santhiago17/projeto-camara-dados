-- mês de referência da cota (ano/mes), e não a data do documento, que pode vir nula
select
    format_string('%04d-%02d', f.ano, f.mes) as ano_mes,
    dp.sigla                       as partido,
    dep.uf,
    count(*)                       as qtd_despesas,
    sum(f.valor_liquido)           as valor_liquido_total
from {{ ref('fct_despesas') }} f
join {{ ref('dim_deputado') }} dep on f.deputado_id = dep.deputado_id
left join {{ ref('dim_partido') }} dp on dep.partido_id = dp.partido_id
group by f.ano, f.mes, dp.sigla, dep.uf
