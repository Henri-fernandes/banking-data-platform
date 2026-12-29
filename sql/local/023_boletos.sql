CREATE TABLE raw_boletos (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_boleto (
    id_artefato TEXT NOT NULL REFERENCES raw_boletos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_boleto TEXT NOT NULL,
    id_cliente_pagador TEXT NOT NULL,
    id_conta_beneficiaria TEXT NOT NULL,
    dt_emissao TEXT NOT NULL,
    dt_vencimento TEXT NOT NULL,
    vl_nominal TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_boleto (
    id_boleto TEXT PRIMARY KEY NOT NULL,
    id_cliente_pagador TEXT NOT NULL,
    id_conta_beneficiaria TEXT NOT NULL,
    dt_emissao TEXT NOT NULL,
    dt_vencimento TEXT NOT NULL,
    vl_nominal TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_boleto(id_artefato, nr_registro)
);

CREATE TABLE bronze_evento_boleto (
    id_artefato TEXT NOT NULL REFERENCES raw_boletos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_evento TEXT NOT NULL,
    id_boleto TEXT NOT NULL,
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_evento_boleto (
    id_evento TEXT PRIMARY KEY NOT NULL,
    id_boleto TEXT NOT NULL REFERENCES silver_boleto(id_boleto),
    dt_evento TEXT NOT NULL,
    tp_evento TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_evento_boleto(id_artefato, nr_registro)
);

CREATE TABLE bronze_liquidacao (
    id_artefato TEXT NOT NULL REFERENCES raw_boletos(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_liquidacao TEXT NOT NULL,
    id_boleto TEXT NOT NULL,
    dt_pagamento TEXT NOT NULL,
    dt_liquidacao TEXT NOT NULL,
    vl_liquidado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_liquidacao (
    id_liquidacao TEXT PRIMARY KEY NOT NULL,
    id_boleto TEXT NOT NULL REFERENCES silver_boleto(id_boleto),
    dt_pagamento TEXT NOT NULL,
    dt_liquidacao TEXT NOT NULL,
    vl_liquidado TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_artefato, nr_registro),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_liquidacao(id_artefato, nr_registro)
);
