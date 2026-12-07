select
    partido_id,
    sigla,
    nome
from {{ ref('stg_partidos') }}
