CREATE TABLE raw_credito_originacao (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_proposta (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_originacao(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_proposta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_modalidade TEXT NOT NULL,
    dt_proposta TEXT NOT NULL,
    vl_solicitado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_proposta (
    id_proposta TEXT PRIMARY KEY NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_modalidade TEXT NOT NULL,
    dt_proposta TEXT NOT NULL,
    vl_solicitado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_proposta(id_artefato, nr_registro)
);

CREATE TABLE bronze_decisao (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_originacao(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_decisao TEXT NOT NULL,
    id_proposta TEXT NOT NULL,
    dt_decisao TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_decisao (
    id_decisao TEXT PRIMARY KEY NOT NULL,
    id_proposta TEXT NOT NULL REFERENCES silver_proposta(id_proposta),
    dt_decisao TEXT NOT NULL,
    cd_resultado TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    UNIQUE (id_decisao, id_proposta),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_decisao(id_artefato, nr_registro)
);

CREATE TABLE bronze_proposta_contrato (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_originacao(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_contrato TEXT NOT NULL,
    id_proposta TEXT NOT NULL,
    id_decisao TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_proposta_contrato (
    id_contrato TEXT PRIMARY KEY NOT NULL,
    id_proposta TEXT NOT NULL,
    id_decisao TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_decisao, id_proposta) REFERENCES silver_decisao(id_decisao, id_proposta),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_proposta_contrato(id_artefato, nr_registro)
);
