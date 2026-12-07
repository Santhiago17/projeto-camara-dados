select
    d.deputado_id,
    d.nome,
    d.sigla_partido,
    p.partido_id,
    d.uf,
    d.legislatura_id,
    d.email,
    d.url_foto
from {{ ref('stg_deputados') }} d
left join {{ ref('stg_partidos') }} p
    on d.sigla_partido = p.sigla
