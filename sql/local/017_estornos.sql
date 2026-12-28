CREATE TABLE raw_estornos (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_motivo_estorno (
    id_artefato TEXT NOT NULL REFERENCES raw_estornos(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_motivo TEXT NOT NULL,
    nm_motivo TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_motivo_estorno (
    cd_motivo TEXT PRIMARY KEY NOT NULL,
    nm_motivo TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_motivo_estorno(id_artefato, nr_registro)
);

CREATE TABLE bronze_estorno (
    id_artefato TEXT NOT NULL REFERENCES raw_estornos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_estorno TEXT NOT NULL,
    id_recebimento TEXT NOT NULL,
    cd_motivo TEXT NOT NULL,
    dt_estorno TEXT NOT NULL,
    vl_estorno TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_estorno (
    id_estorno TEXT PRIMARY KEY NOT NULL,
    id_recebimento TEXT NOT NULL,
    cd_motivo TEXT NOT NULL REFERENCES silver_motivo_estorno(cd_motivo),
    dt_estorno TEXT NOT NULL,
    vl_estorno TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_estorno(id_artefato, nr_registro)
);
