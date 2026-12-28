CREATE TABLE raw_consorcios (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_grupo (
    id_artefato TEXT NOT NULL REFERENCES raw_consorcios(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_grupo TEXT NOT NULL,
    tp_bem TEXT NOT NULL,
    dt_inicio TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_grupo (
    id_grupo TEXT PRIMARY KEY NOT NULL,
    tp_bem TEXT NOT NULL,
    dt_inicio TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_grupo(id_artefato, nr_registro)
);

CREATE TABLE bronze_cota (
    id_artefato TEXT NOT NULL REFERENCES raw_consorcios(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_cota TEXT NOT NULL,
    id_grupo TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    dt_adesao TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_cota (
    id_cota TEXT PRIMARY KEY NOT NULL,
    id_grupo TEXT NOT NULL REFERENCES silver_grupo(id_grupo),
    id_cliente TEXT NOT NULL,
    dt_adesao TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_cota(id_artefato, nr_registro)
);

CREATE TABLE bronze_assembleia (
    id_artefato TEXT NOT NULL REFERENCES raw_consorcios(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_assembleia TEXT NOT NULL,
    id_grupo TEXT NOT NULL,
    dt_assembleia TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_assembleia (
    id_assembleia TEXT PRIMARY KEY NOT NULL,
    id_grupo TEXT NOT NULL REFERENCES silver_grupo(id_grupo),
    dt_assembleia TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_assembleia(id_artefato, nr_registro)
);

CREATE TABLE bronze_contemplacao (
    id_artefato TEXT NOT NULL REFERENCES raw_consorcios(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_contemplacao TEXT NOT NULL,
    id_cota TEXT NOT NULL,
    id_assembleia TEXT NOT NULL,
    tp_contemplacao TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_contemplacao (
    id_contemplacao TEXT PRIMARY KEY NOT NULL,
    id_cota TEXT NOT NULL REFERENCES silver_cota(id_cota),
    id_assembleia TEXT NOT NULL REFERENCES silver_assembleia(id_assembleia),
    tp_contemplacao TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    UNIQUE (id_cota, id_assembleia),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_contemplacao(id_artefato, nr_registro)
);
