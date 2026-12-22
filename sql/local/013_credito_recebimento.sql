CREATE TABLE raw_credito_recebimento (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_recebimento (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_recebimento(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_recebimento TEXT NOT NULL,
    id_contrato TEXT NOT NULL,
    dt_recebimento TEXT NOT NULL,
    vl_recebido TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_recebimento (
    id_recebimento TEXT PRIMARY KEY NOT NULL,
    id_contrato TEXT NOT NULL,
    dt_recebimento TEXT NOT NULL,
    vl_recebido TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_recebimento(id_artefato, nr_registro)
);

CREATE TABLE bronze_alocacao (
    id_artefato TEXT NOT NULL REFERENCES raw_credito_recebimento(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_pagamento TEXT NOT NULL,
    id_recebimento TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_alocacao (
    id_pagamento TEXT PRIMARY KEY NOT NULL,
    id_recebimento TEXT NOT NULL REFERENCES silver_recebimento(id_recebimento),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_alocacao(id_artefato, nr_registro)
);
