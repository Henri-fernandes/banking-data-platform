CREATE TABLE raw_sgs (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL,
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL,
    url_origem TEXT NOT NULL,
    dt_captura TEXT NOT NULL
);

CREATE TABLE bronze_serie (
    id_artefato TEXT NOT NULL REFERENCES raw_sgs(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_serie TEXT NOT NULL,
    nm_serie TEXT NOT NULL,
    cd_grupo TEXT NOT NULL,
    cd_unidade TEXT NOT NULL,
    nm_fornecedor TEXT NOT NULL,
    url_fonte TEXT NOT NULL,
    cd_licenca TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_observacao (
    id_artefato TEXT NOT NULL REFERENCES raw_sgs(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_serie TEXT NOT NULL,
    ds_data TEXT NOT NULL,
    ds_valor TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_serie (
    cd_serie INTEGER PRIMARY KEY NOT NULL,
    nm_serie TEXT NOT NULL,
    cd_grupo TEXT NOT NULL,
    cd_unidade TEXT NOT NULL,
    nm_fornecedor TEXT NOT NULL,
    url_fonte TEXT NOT NULL,
    cd_licenca TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_serie(id_artefato, nr_registro)
);

CREATE TABLE silver_observacao (
    cd_serie INTEGER NOT NULL REFERENCES silver_serie(cd_serie),
    dt_referencia TEXT NOT NULL,
    vl_observado TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    PRIMARY KEY (cd_serie, dt_referencia),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_observacao(id_artefato, nr_registro)
);

CREATE VIEW dm_serie AS
SELECT cd_serie, nm_serie, cd_grupo, cd_unidade, nm_fornecedor, url_fonte, cd_licenca, id_artefato, nr_registro
FROM silver_serie;

CREATE VIEW ft_cambio AS
SELECT o.cd_serie, o.dt_referencia, o.vl_observado, o.id_artefato, o.nr_registro
FROM silver_observacao o JOIN silver_serie s ON o.cd_serie = s.cd_serie
WHERE s.cd_grupo = 'CAMBIO';

CREATE VIEW ft_juros AS
SELECT o.cd_serie, o.dt_referencia, o.vl_observado, o.id_artefato, o.nr_registro
FROM silver_observacao o JOIN silver_serie s ON o.cd_serie = s.cd_serie
WHERE s.cd_grupo = 'JUROS';
