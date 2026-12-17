CREATE TABLE raw_credito (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE dm_data (
    dt_data TEXT PRIMARY KEY NOT NULL,
    nr_ano INTEGER NOT NULL,
    nr_mes INTEGER NOT NULL CHECK (nr_mes BETWEEN 1 AND 12),
    nr_dia INTEGER NOT NULL CHECK (nr_dia BETWEEN 1 AND 31),
    fl_fim_mes INTEGER NOT NULL CHECK (fl_fim_mes IN (0, 1))
);

CREATE TABLE bronze_modalidade (
    id_artefato TEXT NOT NULL REFERENCES raw_credito(id_artefato),
    nr_registro INTEGER NOT NULL,
    cd_modalidade TEXT NOT NULL,
    nm_modalidade TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_contrato (
    id_artefato TEXT NOT NULL REFERENCES raw_credito(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_contrato TEXT NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_modalidade TEXT NOT NULL,
    dt_contrato TEXT NOT NULL,
    vl_contratado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_parcela (
    id_artefato TEXT NOT NULL REFERENCES raw_credito(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_parcela TEXT NOT NULL,
    id_contrato TEXT NOT NULL,
    nr_parcela TEXT NOT NULL,
    dt_vencimento TEXT NOT NULL,
    vl_parcela TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_pagamento (
    id_artefato TEXT NOT NULL REFERENCES raw_credito(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_pagamento TEXT NOT NULL,
    id_parcela TEXT NOT NULL,
    dt_pagamento TEXT NOT NULL,
    vl_pago TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_modalidade (
    cd_modalidade TEXT PRIMARY KEY NOT NULL,
    nm_modalidade TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_modalidade(id_artefato, nr_registro)
);

CREATE TABLE silver_contrato (
    id_contrato TEXT PRIMARY KEY NOT NULL,
    id_cliente TEXT NOT NULL,
    cd_modalidade TEXT NOT NULL REFERENCES silver_modalidade(cd_modalidade),
    dt_contrato TEXT NOT NULL REFERENCES dm_data(dt_data),
    vl_contratado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda = 'BRL'),
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    UNIQUE (id_contrato, cd_moeda),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_contrato(id_artefato, nr_registro)
);

CREATE TABLE silver_parcela (
    id_parcela TEXT PRIMARY KEY NOT NULL,
    id_contrato TEXT NOT NULL,
    nr_parcela INTEGER NOT NULL CHECK (nr_parcela > 0),
    dt_vencimento TEXT NOT NULL REFERENCES dm_data(dt_data),
    vl_parcela TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda = 'BRL'),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_contrato, nr_parcela),
    UNIQUE (id_parcela, cd_moeda),
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_contrato, cd_moeda) REFERENCES silver_contrato(id_contrato, cd_moeda),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_parcela(id_artefato, nr_registro)
);

CREATE TABLE silver_pagamento (
    id_pagamento TEXT PRIMARY KEY NOT NULL,
    id_parcela TEXT NOT NULL,
    dt_pagamento TEXT NOT NULL REFERENCES dm_data(dt_data),
    vl_pago TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda = 'BRL'),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_parcela, cd_moeda) REFERENCES silver_parcela(id_parcela, cd_moeda),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_pagamento(id_artefato, nr_registro)
);

CREATE VIEW dm_modalidade AS
SELECT cd_modalidade, nm_modalidade, id_artefato, nr_registro FROM silver_modalidade;

CREATE VIEW ft_contrato AS
SELECT id_contrato, id_cliente, cd_modalidade, dt_contrato, vl_contratado, cd_moeda,
       id_publicacao_cliente, id_artefato, nr_registro
FROM silver_contrato;

CREATE VIEW ft_parcela AS
SELECT id_parcela, id_contrato, nr_parcela, dt_vencimento, vl_parcela, cd_moeda, id_artefato, nr_registro
FROM silver_parcela;

CREATE VIEW ft_pagamento AS
SELECT id_pagamento, id_parcela, dt_pagamento, vl_pago, cd_moeda, id_artefato, nr_registro
FROM silver_pagamento;
