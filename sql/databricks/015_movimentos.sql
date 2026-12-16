-- DATA-029. Criar os objetos por etapa, conforme specs/0033-movimentos-conta.md.

CREATE SCHEMA bronze.contas COMMENT 'Movimentos de conta na camada Bronze';

CREATE SCHEMA silver.contas COMMENT 'Movimentos de conta na camada Silver';

CREATE TABLE raw.ingestao.movimento (
    id_artefato STRING NOT NULL,
    cd_fonte STRING NOT NULL,
    hash_sha256 STRING NOT NULL,
    qt_bytes BIGINT NOT NULL,
    conteudo BINARY NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.movimentos.version' = '1');

CREATE TABLE bronze.contas.movimento (
    id_artefato STRING NOT NULL,
    nr_registro BIGINT NOT NULL,
    id_movimento STRING NOT NULL,
    id_conta STRING NOT NULL,
    dt_movimento STRING NOT NULL,
    vl_movimento STRING NOT NULL,
    cd_moeda STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.movimentos.version' = '1');

CREATE TABLE silver.contas.movimento (
    id_movimento STRING NOT NULL,
    id_conta STRING NOT NULL,
    dt_movimento DATE NOT NULL,
    vl_movimento DECIMAL(18,2) NOT NULL,
    cd_moeda STRING NOT NULL,
    id_artefato STRING NOT NULL,
    nr_registro BIGINT NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.movimentos.version' = '1');

CREATE VIEW gold.contas.ft_movimento
COMMENT 'Movimentos individuais de conta com linhagem de origem'
AS
SELECT id_movimento, id_conta, dt_movimento, vl_movimento, cd_moeda, id_artefato, nr_registro
FROM silver.contas.movimento;
