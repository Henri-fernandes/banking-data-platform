CREATE TABLE raw_credito_evento (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_tipo_garantia (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_evento(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_tipo_garantia TEXT NOT NULL,
    nm_tipo_garantia TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_garantia (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_evento(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_garantia TEXT NOT NULL,
    id_contrato TEXT NOT NULL,
    cd_tipo_garantia TEXT NOT NULL,
    dt_registro TEXT NOT NULL,
    vl_declarado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_renegociacao (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_evento(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_renegociacao TEXT NOT NULL,
    id_contrato TEXT NOT NULL,
    dt_renegociacao TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_cobranca (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_evento(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_cobranca TEXT NOT NULL,
    id_parcela TEXT NOT NULL,
    dt_cobranca TEXT NOT NULL,
    cd_canal TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_tipo_garantia (
    cd_tipo_garantia TEXT PRIMARY KEY NOT NULL,
    nm_tipo_garantia TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_tipo_garantia(id_artefato, nr_registro)
);

CREATE TABLE silver_garantia (
    id_garantia TEXT PRIMARY KEY NOT NULL,
    id_contrato TEXT NOT NULL,
    cd_tipo_garantia TEXT NOT NULL REFERENCES silver_tipo_garantia(cd_tipo_garantia),
    dt_registro TEXT NOT NULL,
    vl_declarado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda = 'BRL'),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_garantia(id_artefato, nr_registro)
);

CREATE TABLE silver_renegociacao (
    id_renegociacao TEXT PRIMARY KEY NOT NULL,
    id_contrato TEXT NOT NULL,
    dt_renegociacao TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_renegociacao(id_artefato, nr_registro)
);

CREATE TABLE silver_cobranca (
    id_cobranca TEXT PRIMARY KEY NOT NULL,
    id_parcela TEXT NOT NULL,
    dt_cobranca TEXT NOT NULL,
    cd_canal TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_cobranca(id_artefato, nr_registro)
);

CREATE VIEW dm_tipo_garantia AS
SELECT cd_tipo_garantia, nm_tipo_garantia, id_artefato, nr_registro FROM silver_tipo_garantia;

CREATE VIEW ft_garantia AS
SELECT id_garantia, id_contrato, cd_tipo_garantia, dt_registro, vl_declarado, cd_moeda, id_artefato, nr_registro
FROM silver_garantia;

CREATE VIEW ft_renegociacao AS
SELECT id_renegociacao, id_contrato, dt_renegociacao, cd_resultado, id_artefato, nr_registro
FROM silver_renegociacao;

CREATE VIEW ft_cobranca AS
SELECT id_cobranca, id_parcela, dt_cobranca, cd_canal, cd_resultado, id_artefato, nr_registro
FROM silver_cobranca;
