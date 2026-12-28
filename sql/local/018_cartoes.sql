CREATE TABLE raw_cartoes (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_cartao (
    id_artefato TEXT NOT NULL REFERENCES raw_cartoes(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_cartao TEXT NOT NULL,
    id_conta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    dt_emissao TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_cartao (
    id_cartao TEXT PRIMARY KEY NOT NULL,
    id_conta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    dt_emissao TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_cartao(id_artefato, nr_registro)
);

CREATE TABLE bronze_transacao (
    id_artefato TEXT NOT NULL REFERENCES raw_cartoes(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_transacao TEXT NOT NULL,
    id_cartao TEXT NOT NULL,
    dt_transacao TEXT NOT NULL,
    vl_transacao TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_transacao (
    id_transacao TEXT PRIMARY KEY NOT NULL,
    id_cartao TEXT NOT NULL REFERENCES silver_cartao(id_cartao),
    dt_transacao TEXT NOT NULL,
    vl_transacao TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_transacao(id_artefato, nr_registro)
);

CREATE TABLE bronze_evento_cartao (
    id_artefato TEXT NOT NULL REFERENCES raw_cartoes(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_evento TEXT NOT NULL,
    id_cartao TEXT NOT NULL,
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_evento_cartao (
    id_evento TEXT PRIMARY KEY NOT NULL,
    id_cartao TEXT NOT NULL REFERENCES silver_cartao(id_cartao),
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_evento_cartao(id_artefato, nr_registro)
);
