# Pipeline de dados da Câmara dos Deputados

Projeto de estudo de engenharia de dados: API pública → Databricks (Unity Catalog) → dbt → camada ouro.

```
API Dados Abertos ──► Python (extract) ──► Volume UC (JSONL)
                                              │  COPY INTO
                                              ▼
                                   camara.bronze  (Delta, dado cru + metadados)
                                              │  dbt (staging)
                                              ▼
                                   camara.silver  (limpo, tipado, deduplicado)
                                              │  dbt (marts)
                                              ▼
                                   camara.gold    (dimensões, fato e agregados)
```

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `infra/` | SQL de setup do catálogo, schemas, Volume e exemplos de grants |
| `ingestao/` | Extração da API (`extract.py`) e carga na bronze (`load_bronze.py`) |
| `dbt/` | Modelos `staging` (silver) e `marts` (gold), testes e fontes |
| `.github/workflows/` | CI (lint + `dbt parse`) |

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
   Dica: comece com `partidos` e `deputados` para validar o fluxo antes das despesas (~513 deputados, uma chamada cada).
5. **dbt (silver e gold):**
   ```powershell
   Copy-Item dbt\profiles.yml.example dbt\profiles.yml
   cd dbt
   dbt build
   dbt docs generate
   ```

## Modelo dimensional (gold)

`fct_despesas` (uma linha por documento) ligada a `dim_deputado`, `dim_partido`, `dim_fornecedor`, `dim_tipo_despesa` e `dim_data`. Agregado pronto para dashboard: `mart_gasto_mensal_partido`.

## Decisões e pontos de atenção

- **Idempotência:** `COPY INTO` ignora arquivos já carregados; o staging deduplica por chave e mantém o registro mais recente.
- **Chave das despesas:** `codDocumento` pode ser 0/nulo, então a chave é um hash de vários campos.
- **Valores negativos** (estornos) são mantidos; documente/trate conforme a análise.
- **Free Edition:** só serverless e com cotas. Comece com um ano de despesas.

## Roadmap

- [ ] Backfill via CSV anual de despesas (mais rápido que a API)
- [ ] SCD tipo 2 em `dim_deputado`
- [ ] Databricks Workflow: ingestão → `dbt build`
- [ ] `dbt build` no CI com schema de dev
- [ ] Dashboard (AI/BI) sobre `mart_gasto_mensal_partido`
