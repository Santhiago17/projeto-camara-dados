-- Exemplo de governança (Fase 2). Ajuste os grupos para o seu workspace.
-- Consumidores só enxergam a camada gold:
-- GRANT USE CATALOG ON CATALOG camara TO `analistas`;
-- GRANT USE SCHEMA, SELECT ON SCHEMA camara.gold TO `analistas`;

-- Tags e comentários ajudam na descoberta no Catalog Explorer:
-- ALTER SCHEMA camara.gold SET TAGS ('camada' = 'ouro', 'dominio' = 'legislativo');
-- COMMENT ON TABLE camara.gold.fct_despesas IS 'Despesas da cota parlamentar (CEAP), uma linha por documento.';
