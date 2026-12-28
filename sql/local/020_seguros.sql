CREATE TABLE raw_seguros (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_produto (
    id_artefato TEXT NOT NULL REFERENCES raw_seguros(id_artefato),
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

CREATE TABLE bronze_apolice (
    id_artefato TEXT NOT NULL REFERENCES raw_seguros(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_apolice TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_produto TEXT NOT NULL,
    dt_inicio TEXT NOT NULL,
    dt_fim TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_apolice (
    id_apolice TEXT PRIMARY KEY NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_produto TEXT NOT NULL REFERENCES silver_produto(cd_produto),
    dt_inicio TEXT NOT NULL,
    dt_fim TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_apolice(id_artefato, nr_registro)
);

CREATE TABLE bronze_sinistro (
    id_artefato TEXT NOT NULL REFERENCES raw_seguros(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_sinistro TEXT NOT NULL,
    id_apolice TEXT NOT NULL,
    dt_ocorrencia TEXT NOT NULL,
    dt_aviso TEXT NOT NULL,
    tp_sinistro TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_sinistro (
    id_sinistro TEXT PRIMARY KEY NOT NULL,
    id_apolice TEXT NOT NULL REFERENCES silver_apolice(id_apolice),
    dt_ocorrencia TEXT NOT NULL,
    dt_aviso TEXT NOT NULL,
    tp_sinistro TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_sinistro(id_artefato, nr_registro)
);
