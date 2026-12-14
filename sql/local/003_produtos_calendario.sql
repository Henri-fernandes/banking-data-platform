CREATE TABLE raw_artefato (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);
CREATE TABLE bronze_produto (
    id_artefato TEXT NOT NULL REFERENCES raw_artefato(id_artefato),
    cd_produto TEXT NOT NULL,
    nm_produto TEXT NOT NULL CHECK (length(trim(nm_produto)) > 0),
    cd_categoria TEXT NOT NULL CHECK (length(trim(cd_categoria)) > 0),
    PRIMARY KEY (id_artefato, cd_produto)
);
CREATE TABLE silver_produto (
    cd_produto TEXT PRIMARY KEY NOT NULL,
    nm_produto TEXT NOT NULL,
    cd_categoria TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    FOREIGN KEY (id_artefato, cd_produto)
        REFERENCES bronze_produto(id_artefato, cd_produto)
);
CREATE TABLE dm_data (
    dt_data TEXT PRIMARY KEY NOT NULL,
    nr_ano INTEGER NOT NULL,
    nr_mes INTEGER NOT NULL CHECK (nr_mes BETWEEN 1 AND 12),
    nr_dia INTEGER NOT NULL CHECK (nr_dia BETWEEN 1 AND 31),
    fl_fim_mes INTEGER NOT NULL CHECK (fl_fim_mes IN (0, 1))
);
