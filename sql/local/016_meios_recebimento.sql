CREATE TABLE raw_meios (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_meio_pagamento (
    id_artefato TEXT NOT NULL REFERENCES raw_meios(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_meio TEXT NOT NULL,
    nm_meio TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_meio_pagamento (
    cd_meio TEXT PRIMARY KEY NOT NULL,
    nm_meio TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_meio_pagamento(id_artefato, nr_registro)
);

CREATE TABLE bronze_recebimento_meio (
    id_artefato TEXT NOT NULL REFERENCES raw_meios(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_recebimento TEXT NOT NULL,
    cd_meio TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_recebimento_meio (
    id_recebimento TEXT PRIMARY KEY NOT NULL,
    cd_meio TEXT NOT NULL REFERENCES silver_meio_pagamento(cd_meio),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_recebimento_meio(id_artefato, nr_registro)
);
