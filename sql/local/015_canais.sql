CREATE TABLE raw_canais (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_canal (
    id_artefato TEXT NOT NULL REFERENCES raw_canais(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_canal TEXT NOT NULL,
    nm_canal TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_canal (
    cd_canal TEXT PRIMARY KEY NOT NULL,
    nm_canal TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_canal(id_artefato, nr_registro)
);

CREATE TABLE bronze_movimento_canal (
    id_artefato TEXT NOT NULL REFERENCES raw_canais(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_movimento TEXT NOT NULL,
    cd_canal TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_movimento_canal (
    id_movimento TEXT PRIMARY KEY NOT NULL,
    cd_canal TEXT NOT NULL REFERENCES silver_canal(cd_canal),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_movimento_canal(id_artefato, nr_registro)
);

CREATE TABLE bronze_proposta_canal (
    id_artefato TEXT NOT NULL REFERENCES raw_canais(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_proposta TEXT NOT NULL,
    cd_canal TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_proposta_canal (
    id_proposta TEXT PRIMARY KEY NOT NULL,
    cd_canal TEXT NOT NULL REFERENCES silver_canal(cd_canal),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_proposta_canal(id_artefato, nr_registro)
);
