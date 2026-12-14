-- DATA-014: DDL preparado localmente; ainda nao executado no Databricks.
-- Requer autorizacao propria, namespaces preparados e preflight de colisoes.
-- Destinos: raw.ingestao; bronze.referencia/cadastro; silver.controle/cadastro.
-- Escritores/leitores atuais usam o layout antigo; migracao ainda nao implementada.
-- Sem grants, LOCATION, chaves impostas ou transacao entre tabelas/catalogos.
CREATE TABLE raw.ingestao.artefato (
    id_artefato STRING NOT NULL,
    cd_fonte STRING NOT NULL,
    dt_referencia DATE NOT NULL,
    nr_revisao BIGINT NOT NULL,
    hash_sha256 STRING NOT NULL,
    qt_bytes BIGINT NOT NULL,
    conteudo BINARY NOT NULL,
    dh_captura TIMESTAMP NOT NULL,
    status STRING NOT NULL,
    qt_registros BIGINT NOT NULL,
    ds_erro STRING,
    url_origem STRING
) USING DELTA TBLPROPERTIES (
    'bdp.customer_geography.version' = '1',
    'bdp.customer_geography.layout' = 'layer_domain_pt_v1'
);
CREATE TABLE bronze.referencia.uf (
    id_artefato STRING NOT NULL,
    cd_uf BIGINT NOT NULL,
    sg_uf STRING NOT NULL,
    nm_uf STRING NOT NULL,
    cd_regiao BIGINT NOT NULL,
    nm_regiao STRING NOT NULL
) USING DELTA TBLPROPERTIES (
    'bdp.customer_geography.version' = '1',
    'bdp.customer_geography.layout' = 'layer_domain_pt_v1'
);
CREATE TABLE bronze.cadastro.cliente (
    id_artefato STRING NOT NULL,
    nr_registro BIGINT NOT NULL,
    id_cliente STRING NOT NULL,
    tp_cliente STRING NOT NULL,
    sg_uf STRING NOT NULL
) USING DELTA TBLPROPERTIES (
    'bdp.customer_geography.version' = '1',
    'bdp.customer_geography.layout' = 'layer_domain_pt_v1'
);
CREATE TABLE silver.controle.publicacao (
    id_publicacao STRING NOT NULL,
    dt_referencia DATE NOT NULL,
    nr_revisao BIGINT NOT NULL,
    id_artefato_cliente STRING NOT NULL,
    id_artefato_uf STRING NOT NULL,
    hash_contratos STRING NOT NULL,
    manifesto_contratos STRING NOT NULL,
    dh_publicacao TIMESTAMP NOT NULL
) USING DELTA TBLPROPERTIES (
    'bdp.customer_geography.version' = '1',
    'bdp.customer_geography.layout' = 'layer_domain_pt_v1'
);
CREATE VIEW silver.cadastro.cliente_uf AS
SELECT r.id_publicacao, r.dt_referencia, r.nr_revisao, c.id_cliente,
       c.tp_cliente, c.sg_uf, s.cd_uf, s.nm_uf,
       s.cd_regiao, s.nm_regiao, r.id_artefato_cliente, r.id_artefato_uf
FROM silver.controle.publicacao r
JOIN bronze.cadastro.cliente c ON c.id_artefato = r.id_artefato_cliente
JOIN bronze.referencia.uf s ON s.id_artefato = r.id_artefato_uf
    AND s.sg_uf = c.sg_uf;
