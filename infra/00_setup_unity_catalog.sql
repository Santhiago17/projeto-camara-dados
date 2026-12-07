-- Rode no SQL Editor do Databricks (uma vez).
-- Cria o catálogo, os schemas da arquitetura medallion e o Volume de arquivos brutos.

CREATE CATALOG IF NOT EXISTS camara
  COMMENT 'Dados abertos da Câmara dos Deputados (projeto de estudo de engenharia de dados)';

CREATE SCHEMA IF NOT EXISTS camara.bronze
  COMMENT 'Dados crus, como vieram da API, com metadados de carga';
CREATE SCHEMA IF NOT EXISTS camara.silver
  COMMENT 'Dados limpos, tipados e deduplicados (modelos dbt de staging)';
CREATE SCHEMA IF NOT EXISTS camara.gold
  COMMENT 'Modelo dimensional pronto para consumo (marts dbt)';

-- Área de pouso dos arquivos JSON extraídos da API
CREATE VOLUME IF NOT EXISTS camara.bronze.raw
  COMMENT 'Arquivos JSONL brutos extraídos da API da Câmara';
