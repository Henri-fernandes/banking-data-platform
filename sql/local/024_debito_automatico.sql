CREATE TABLE raw_debito_automatico (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_autorizacao (
    id_artefato TEXT NOT NULL REFERENCES raw_debito_automatico(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_autorizacao TEXT NOT NULL,
    id_conta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    dt_autorizacao TEXT NOT NULL,
    cd_convenio TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_autorizacao (
    id_autorizacao TEXT PRIMARY KEY NOT NULL,
    id_conta TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    dt_autorizacao TEXT NOT NULL,
    cd_convenio TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_autorizacao(id_artefato, nr_registro)
);

CREATE TABLE bronze_agendamento (
    id_artefato TEXT NOT NULL REFERENCES raw_debito_automatico(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_agendamento TEXT NOT NULL,
    id_autorizacao TEXT NOT NULL,
    dt_prevista TEXT NOT NULL,
    vl_agendado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_agendamento (
    id_agendamento TEXT PRIMARY KEY NOT NULL,
    id_autorizacao TEXT NOT NULL REFERENCES silver_autorizacao(id_autorizacao),
    dt_prevista TEXT NOT NULL,
    vl_agendado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_agendamento(id_artefato, nr_registro)
);

CREATE TABLE bronze_ocorrencia (
    id_artefato TEXT NOT NULL REFERENCES raw_debito_automatico(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_ocorrencia TEXT NOT NULL,
    id_agendamento TEXT NOT NULL,
    dt_ocorrencia TEXT NOT NULL,
    tp_ocorrencia TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_ocorrencia (
    id_ocorrencia TEXT PRIMARY KEY NOT NULL,
    id_agendamento TEXT NOT NULL REFERENCES silver_agendamento(id_agendamento),
    dt_ocorrencia TEXT NOT NULL,
    tp_ocorrencia TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_ocorrencia(id_artefato, nr_registro)
);
