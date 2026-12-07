with fonte as (

    select * from {{ source('bronze', 'deputados') }}

),

deduplicado as (

    select
        *,
        row_number() over (partition by id order by _ingested_at desc) as rn
    from fonte

)

select
    cast(id as bigint)          as deputado_id,
    trim(nome)                  as nome,
    upper(trim(siglaPartido))   as sigla_partido,
    upper(trim(siglaUf))        as uf,
    cast(idLegislatura as int)  as legislatura_id,
    lower(trim(email))          as email,
    urlFoto                     as url_foto,
    _ingested_at
from deduplicado
where rn = 1
