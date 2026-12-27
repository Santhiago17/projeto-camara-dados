# Pipeline de dados da Câmara dos Deputados

Projeto de estudo de engenharia de dados. Consome a API pública de Dados Abertos da Câmara dos Deputados, cataloga tudo no **Databricks (Unity Catalog)**, modela com **dbt** e entrega um modelo dimensional na **camada ouro**.

![Arquitetura do pipeline](docs/arquitetura.svg)

## Visão geral

O projeto segue a **arquitetura medallion** (bronze → silver → gold) e separa claramente duas responsabilidades:

- **EL (Extract + Load), em Python:** busca os dados da API e os pousa como estão no Databricks. Não transforma nada.
- **T (Transform), em dbt:** toda limpeza e modelagem acontece em SQL, a partir da bronze.

Tudo vive em um único catálogo do Unity Catalog, o `camara`, com um schema por camada.

## Camadas

| Camada | Schema | Quem produz | Conteúdo | Materialização |
|---|---|---|---|---|
| Landing | `camara.bronze.raw` (Volume) | `extract.py` | Arquivos JSONL exatamente como saíram da API | arquivos |
| **Bronze** | `camara.bronze` | `load_bronze.py` (`COPY INTO`) | Tabelas Delta com o dado cru + `_ingested_at` e `_source_file` | tabela Delta |
| **Silver** | `camara.silver` | dbt (`models/staging`) | Dado tipado, normalizado e deduplicado (`stg_*`) | view |
| **Gold** | `camara.gold` | dbt (`models/marts`) | Dimensões, fato e agregados prontos para consumo | tabela / incremental |

## Fluxo de dados

1. **Extração:** `ingestao/extract.py` pagina a API (100 itens por página, com retry e backoff exponencial) e grava JSON Lines em `data/raw/`. Com `--upload`, envia o arquivo ao Volume `camara.bronze.raw`.
2. **Carga bronze:** `ingestao/load_bronze.py` roda `COPY INTO` do Volume para tabelas Delta. O schema é inferido e evolui sozinho (`mergeSchema`). Cada linha ganha metadados de carga.
3. **Staging (silver):** os modelos `stg_*` convertem tipos, limpam textos, normalizam CNPJ/CPF e **deduplicam** mantendo o registro mais recente.
4. **Marts (gold):** dimensões e fato em esquema estrela, mais um agregado para dashboards.

## Modelo dimensional (gold)

```mermaid
erDiagram
    fct_despesas }o--|| dim_deputado : "deputado_id"
    fct_despesas }o--|| dim_fornecedor : "fornecedor_id"
    fct_despesas }o--|| dim_tipo_despesa : "tipo_despesa_id"
    fct_despesas }o--|| dim_data : "data_id"
    dim_deputado }o--o| dim_partido : "partido_id"

    fct_despesas {
        string despesa_id PK
        bigint deputado_id FK
        string fornecedor_id FK
        string tipo_despesa_id FK
        int data_id FK
        decimal valor_documento
        decimal valor_glosa
        decimal valor_liquido
    }
    dim_deputado {
        bigint deputado_id PK
        string nome
        string uf
        bigint partido_id FK
    }
    dim_partido {
        bigint partido_id PK
        string sigla
        string nome
    }
    dim_fornecedor {
        string fornecedor_id PK
        string cnpj_cpf_fornecedor
        string tipo_pessoa
    }
    dim_tipo_despesa {
        string tipo_despesa_id PK
        string tipo_despesa
    }
    dim_data {
        int data_id PK
        date data
        string ano_mes
    }
```

- **Grão da fato:** uma linha por documento de despesa da cota parlamentar (CEAP).
- **Agregado:** `mart_gasto_mensal_partido` (gasto mensal por partido e UF), pensado para dashboards.

## Decisões de design

- **Python só faz EL.** Manter a transformação toda no dbt deixa o linhagem clara no Unity Catalog e os testes em um só lugar.
- **`COPY INTO` é idempotente.** Arquivos já carregados são ignorados, então reexecutar não duplica dados. Se a mesma informação chegar em arquivos diferentes, o staging deduplica.
- **Um registro por deputado.** A listagem da API repete o deputado a cada troca de partido; a extração remove as repetições e usa o partido do `ultimoStatus`.
- **Chave sintética em `despesas`.** `codDocumento` pode vir zerado ou nulo na API, então `despesa_id` é um hash de vários campos.
- **Sinal de `valor_liquido` corrigido no staging.** A API devolve `valorLiquido` com sinal invertido em boa parte das linhas; vale o sinal de `valorDocumento` (negativo = estorno). Um teste garante a consistência.
- **Mart pelo mês de referência.** O agregado usa `ano`/`mes` da cota, porque a data do documento pode vir nula.
- **Staging como view, marts como tabela.** Staging não ocupa armazenamento e reflete a bronze na hora; os marts são materializados para consulta rápida. `fct_despesas` é incremental (`merge`) por `_ingested_at`.
- **Schemas exatos.** A macro `generate_schema_name` faz o dbt usar `silver` e `gold` literalmente, sem prefixar com o schema do target.
- **Segredos fora do código.** Credenciais ficam no `.env` (ignorado pelo git); só o `.env.example` é versionado.

## Tecnologias

| Papel | Ferramenta |
|---|---|
| Fonte | API Dados Abertos da Câmara (`dadosabertos.camara.leg.br`) |
| Ingestão | Python 3.12 (`requests`, `databricks-sdk`, `databricks-sql-connector`) |
| Plataforma | Databricks (Free Edition) com Unity Catalog e SQL Warehouse serverless |
| Armazenamento | Delta Lake |
| Transformação | dbt-core + dbt-databricks |
| CI | GitHub Actions (`ruff` + `dbt parse`) |

## Estrutura do repositório

```
projeto-camara-dados/
├── docs/arquitetura.svg        # diagrama da arquitetura
├── infra/                      # SQL de setup do catálogo, schemas, Volume e grants
├── ingestao/
│   ├── camara_api.py           # cliente da API (paginação, retry)
│   ├── extract.py              # API -> JSONL -> Volume
│   └── load_bronze.py          # Volume -> tabelas bronze (COPY INTO)
├── dbt/
│   ├── models/staging/         # silver: stg_* + fontes
│   ├── models/marts/           # gold: dim_*, fct_*, mart_*
│   └── macros/                 # generate_schema_name
└── .github/workflows/ci.yml
```

## Como rodar

1. **Databricks:** crie uma conta no Free Edition, gere um token pessoal e anote o HTTP path do SQL Warehouse.
2. **Ambiente local:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env   # preencha com seus dados
   ```
3. **Setup do Unity Catalog:** execute `infra/00_setup_unity_catalog.sql` no SQL Editor.
4. **Ingestão (bronze):**
   ```powershell
   python -m ingestao.extract partidos --upload
   python -m ingestao.extract deputados --legislatura 57 --upload
   python -m ingestao.extract despesas --ano 2024 --legislatura 57 --upload
   python -m ingestao.load_bronze partidos deputados despesas
   ```
   Comece por `partidos` e `deputados` para validar o fluxo; as despesas fazem uma chamada por deputado e demoram mais.
5. **dbt (silver e gold):** o dbt não lê o `.env`, então exporte as variáveis antes:
   ```powershell
   Get-Content .env | Where-Object { $_ -match '^\s*[A-Z_]+=' } | ForEach-Object {
       $k, $v = $_ -split '=', 2
       Set-Item -Path "env:$k" -Value $v.Trim().Trim('"').Trim("'")
   }
   Copy-Item dbt\profiles.yml.example dbt\profiles.yml
   cd dbt
   dbt build
   dbt docs generate
   ```

## Status

- [x] Setup do Unity Catalog (catálogo, schemas, Volume)
- [x] Ingestão de `partidos` e `deputados` na bronze
- [x] Staging e dimensões `dim_partido` / `dim_deputado` (testes passando)
- [x] Ingestão das despesas de 2024 e modelos `fct_despesas`, `dim_fornecedor`, `dim_tipo_despesa`, `dim_data`
- [ ] Backfill via CSV anual de despesas (mais rápido que a API)
- [ ] SCD tipo 2 em `dim_deputado`
- [ ] Databricks Workflow: extração → carga → `dbt build`
- [ ] `dbt build` no CI com schema de desenvolvimento
- [ ] Dashboard (AI/BI) sobre `mart_gasto_mensal_partido`
