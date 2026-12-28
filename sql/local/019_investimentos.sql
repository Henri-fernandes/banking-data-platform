CREATE TABLE raw_investimentos (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_produto (
    id_artefato TEXT NOT NULL REFERENCES raw_investimentos(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_produto TEXT NOT NULL,
    nm_produto TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_produto (
    cd_produto TEXT PRIMARY KEY NOT NULL,
    nm_produto TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_produto(id_artefato, nr_registro)
);

CREATE TABLE bronze_aplicacao (
    id_artefato TEXT NOT NULL REFERENCES raw_investimentos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_aplicacao TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_produto TEXT NOT NULL,
    dt_aplicacao TEXT NOT NULL,
    vl_aplicado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_aplicacao (
    id_aplicacao TEXT PRIMARY KEY NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_produto TEXT NOT NULL REFERENCES silver_produto(cd_produto),
    dt_aplicacao TEXT NOT NULL,
    vl_aplicado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_aplicacao(id_artefato, nr_registro)
);

CREATE TABLE bronze_resgate (
    id_artefato TEXT NOT NULL REFERENCES raw_investimentos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_resgate TEXT NOT NULL,
    id_aplicacao TEXT NOT NULL,
    dt_resgate TEXT NOT NULL,
    vl_resgatado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_resgate (
    id_resgate TEXT PRIMARY KEY NOT NULL,
    id_aplicacao TEXT NOT NULL REFERENCES silver_aplicacao(id_aplicacao),
    dt_resgate TEXT NOT NULL,
    vl_resgatado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_resgate(id_artefato, nr_registro)
);
