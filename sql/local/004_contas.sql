CREATE TABLE raw_artefato (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);
CREATE TABLE bronze_conta (
    id_artefato TEXT NOT NULL REFERENCES raw_artefato(id_artefato),
    id_conta TEXT NOT NULL,
    cd_produto TEXT NOT NULL,
    PRIMARY KEY (id_artefato, id_conta)
);
CREATE TABLE bronze_conta_titular (
    id_artefato TEXT NOT NULL REFERENCES raw_artefato(id_artefato),
    id_conta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    PRIMARY KEY (id_artefato, id_conta, id_cliente)
);
CREATE TABLE silver_conta (
    id_conta TEXT PRIMARY KEY NOT NULL,
    cd_produto TEXT NOT NULL,
    id_artefato_produto TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    FOREIGN KEY (id_artefato, id_conta) REFERENCES bronze_conta(id_artefato, id_conta)
);
CREATE TABLE silver_conta_titular (
    id_conta TEXT NOT NULL REFERENCES silver_conta(id_conta),
    id_cliente TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    PRIMARY KEY (id_conta, id_cliente),
    FOREIGN KEY (id_artefato, id_conta, id_cliente)
        REFERENCES bronze_conta_titular(id_artefato, id_conta, id_cliente)
);
