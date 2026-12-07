with datas as (

    select explode(sequence(to_date('2015-01-01'), to_date('2035-12-31'), interval 1 day)) as data

)

select
    cast(date_format(data, 'yyyyMMdd') as int) as data_id,
    data,
    year(data)                                  as ano,
    month(data)                                 as mes,
    quarter(data)                               as trimestre,
    date_format(data, 'yyyy-MM')                as ano_mes,
    dayofweek(data)                             as dia_da_semana
from datas
