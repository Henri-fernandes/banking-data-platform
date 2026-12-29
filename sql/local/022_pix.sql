CREATE TABLE raw_pix (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_transferencia (
    id_artefato TEXT NOT NULL REFERENCES raw_pix(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_transferencia TEXT NOT NULL,
    id_conta_origem TEXT NOT NULL,
    id_conta_destino TEXT NOT NULL,
    dt_transferencia TEXT NOT NULL,
    vl_transferencia TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_transferencia (
    id_transferencia TEXT PRIMARY KEY NOT NULL,
    id_conta_origem TEXT NOT NULL,
    id_conta_destino TEXT NOT NULL,
    dt_transferencia TEXT NOT NULL,
    vl_transferencia TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_transferencia(id_artefato, nr_registro)
);

CREATE TABLE bronze_evento_transferencia (
    id_artefato TEXT NOT NULL REFERENCES raw_pix(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_evento TEXT NOT NULL,
    id_transferencia TEXT NOT NULL,
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_evento_transferencia (
    id_evento TEXT PRIMARY KEY NOT NULL,
    id_transferencia TEXT NOT NULL REFERENCES silver_transferencia(id_transferencia),
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_evento_transferencia(id_artefato, nr_registro)
);

CREATE TABLE bronze_devolucao (
    id_artefato TEXT NOT NULL REFERENCES raw_pix(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_devolucao TEXT NOT NULL,
    id_transferencia TEXT NOT NULL,
    dt_devolucao TEXT NOT NULL,
    vl_devolucao TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_devolucao (
    id_devolucao TEXT PRIMARY KEY NOT NULL,
    id_transferencia TEXT NOT NULL REFERENCES silver_transferencia(id_transferencia),
    dt_devolucao TEXT NOT NULL,
    vl_devolucao TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_devolucao(id_artefato, nr_registro)
);
