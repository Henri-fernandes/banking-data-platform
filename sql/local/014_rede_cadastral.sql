CREATE TABLE raw_rede (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_regional (
    id_artefato TEXT NOT NULL REFERENCES raw_rede(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_regional TEXT NOT NULL,
    nm_regional TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_regional (
    cd_regional TEXT PRIMARY KEY NOT NULL,
    nm_regional TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_regional(id_artefato, nr_registro)
);

CREATE TABLE bronze_filial (
    id_artefato TEXT NOT NULL REFERENCES raw_rede(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_filial TEXT NOT NULL,
    nm_filial TEXT NOT NULL,
    cd_regional TEXT NOT NULL,
    sg_uf TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_filial (
    cd_filial TEXT PRIMARY KEY NOT NULL,
    nm_filial TEXT NOT NULL,
    cd_regional TEXT NOT NULL REFERENCES silver_regional(cd_regional),
    sg_uf TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_filial(id_artefato, nr_registro)
);

CREATE TABLE bronze_conta_filial (
    id_artefato TEXT NOT NULL REFERENCES raw_rede(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_conta TEXT NOT NULL,
    cd_filial TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_conta_filial (
    id_conta TEXT PRIMARY KEY NOT NULL,
    cd_filial TEXT NOT NULL REFERENCES silver_filial(cd_filial),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_conta_filial(id_artefato, nr_registro)
);
