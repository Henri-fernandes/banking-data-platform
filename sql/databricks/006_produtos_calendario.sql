-- DATA-019. Executar por etapa conforme specs/0023-produtos-databricks.md.
-- Somente lote v1. Confirmar namespaces e ausencia dos destinos antes de criar.
CREATE CATALOG gold COMMENT 'Banking Data Platform: camada Gold';
CREATE SCHEMA gold.auxiliar COMMENT 'Dimensoes compartilhadas';

CREATE TABLE raw.ingestao.produto (
    id_artefato STRING NOT NULL,
    cd_fonte STRING NOT NULL,
    hash_sha256 STRING NOT NULL,
    qt_bytes BIGINT NOT NULL,
    conteudo BINARY NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.produtos.version' = '1');

CREATE TABLE bronze.cadastro.produto (
    id_artefato STRING NOT NULL,
    cd_produto STRING NOT NULL,
    nm_produto STRING NOT NULL,
    cd_categoria STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.produtos.version' = '1');

CREATE TABLE silver.cadastro.produto (
    cd_produto STRING NOT NULL,
    nm_produto STRING NOT NULL,
    cd_categoria STRING NOT NULL,
    id_artefato STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.produtos.version' = '1');

CREATE TABLE gold.auxiliar.dm_data (
    dt_data DATE NOT NULL,
    nr_ano INT NOT NULL,
    nr_mes INT NOT NULL,
    nr_dia INT NOT NULL,
    fl_fim_mes INT NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.produtos.version' = '1');

-- Gravacao dos originais e da Bronze. Conferir ambos antes da Silver.
INSERT INTO raw.ingestao.produto
SELECT 'c9fc97af591b3c58ab458e773a7d39411500abdf0d6f8266c5d84e6c34cdcde6',
       'synthetic.produto.v1', sha2(conteudo, 256), octet_length(conteudo), conteudo
FROM (
    SELECT unhex('63645f70726f6475746f2c6e6d5f70726f6475746f2c63645f63617465676f7269610a43432c436f6e746120636f7272656e74652c434f4e54410a504f55502c506f7570616ec3a7612c434f4e54410a') AS conteudo
) AS arquivo;

INSERT INTO bronze.cadastro.produto VALUES
    ('c9fc97af591b3c58ab458e773a7d39411500abdf0d6f8266c5d84e6c34cdcde6', 'CC', 'Conta corrente', 'CONTA'),
    ('c9fc97af591b3c58ab458e773a7d39411500abdf0d6f8266c5d84e6c34cdcde6', 'POUP', 'Poupança', 'CONTA');

SELECT id_artefato, cd_fonte, hash_sha256, qt_bytes, lower(hex(conteudo)) AS conteudo_hex
FROM raw.ingestao.produto;
SELECT id_artefato, cd_produto, nm_produto, cd_categoria
FROM bronze.cadastro.produto ORDER BY cd_produto;

-- Continuar somente se a comparacao integral de RAW e Bronze passar.
INSERT INTO silver.cadastro.produto
SELECT cd_produto, nm_produto, cd_categoria, id_artefato
FROM bronze.cadastro.produto;

INSERT INTO gold.auxiliar.dm_data
SELECT dt_data, year(dt_data), month(dt_data), dayofmonth(dt_data),
       CASE WHEN dt_data = last_day(dt_data) THEN 1 ELSE 0 END
FROM (
    SELECT explode(sequence(DATE '2026-01-01', DATE '2026-03-31', INTERVAL 1 DAY)) AS dt_data
) AS calendario;

SELECT cd_produto, nm_produto, cd_categoria, id_artefato
FROM silver.cadastro.produto ORDER BY cd_produto;
SELECT dt_data, nr_ano, nr_mes, nr_dia, fl_fim_mes
FROM gold.auxiliar.dm_data ORDER BY dt_data;
