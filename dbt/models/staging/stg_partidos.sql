with fonte as (

    select * from {{ source('bronze', 'partidos') }}

),

deduplicado as (

    select
        *,
        row_number() over (partition by id order by _ingested_at desc) as rn
    from fonte

)

select
    cast(id as bigint) as partido_id,
    upper(trim(sigla)) as sigla,
    trim(nome)         as nome,
    _ingested_at
from deduplicado
where rn = 1
