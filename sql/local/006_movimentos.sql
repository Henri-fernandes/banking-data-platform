CREATE TABLE raw_artefato (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_movimento (
    id_artefato TEXT NOT NULL REFERENCES raw_artefato(id_artefato),
    nr_registro INTEGER NOT NULL CHECK (nr_registro > 0),
    id_movimento TEXT NOT NULL,
    id_conta TEXT NOT NULL,
    dt_movimento TEXT NOT NULL,
    vl_movimento TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_movimento (
    id_movimento TEXT PRIMARY KEY NOT NULL,
    id_conta TEXT NOT NULL,
    dt_movimento TEXT NOT NULL,
    vl_movimento TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda = 'BRL'),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_movimento(id_artefato, nr_registro)
);

CREATE VIEW ft_movimento AS
SELECT id_movimento, id_conta, dt_movimento, vl_movimento, cd_moeda, id_artefato, nr_registro
FROM silver_movimento;
