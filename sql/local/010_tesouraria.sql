CREATE TABLE raw_tesouraria (
    id_artefato TEXT PRIMARY KEY NOT NULL,
    cd_fonte TEXT UNIQUE NOT NULL,
    hash_sha256 TEXT NOT NULL CHECK (length(hash_sha256) = 64),
    qt_bytes INTEGER NOT NULL CHECK (qt_bytes = length(conteudo)),
    conteudo BLOB NOT NULL
);

CREATE TABLE bronze_instrumento (
    id_artefato TEXT NOT NULL REFERENCES raw_tesouraria(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_instrumento TEXT NOT NULL,
    nm_instrumento TEXT NOT NULL,
    cd_classe TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_carteira (
    id_artefato TEXT NOT NULL REFERENCES raw_tesouraria(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_carteira TEXT NOT NULL,
    nm_carteira TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_operacao (
    id_artefato TEXT NOT NULL REFERENCES raw_tesouraria(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_operacao TEXT NOT NULL,
    id_carteira TEXT NOT NULL,
    id_instrumento TEXT NOT NULL,
    dt_operacao TEXT NOT NULL,
    cd_lado TEXT NOT NULL,
    qt_operacao TEXT NOT NULL,
    vl_preco TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE bronze_posicao (
    id_artefato TEXT NOT NULL REFERENCES raw_tesouraria(id_artefato),
    nr_registro INTEGER NOT NULL,
    id_carteira TEXT NOT NULL,
    id_instrumento TEXT NOT NULL,
    dt_posicao TEXT NOT NULL,
    qt_posicao TEXT NOT NULL,
    PRIMARY KEY (id_artefato, nr_registro)
);

CREATE TABLE silver_instrumento (
    id_instrumento TEXT PRIMARY KEY NOT NULL,
    nm_instrumento TEXT NOT NULL,
    cd_classe TEXT NOT NULL,
    cd_moeda TEXT NOT NULL CHECK (cd_moeda IN ('BRL', 'USD')),
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    UNIQUE (id_instrumento, cd_moeda),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_instrumento(id_artefato, nr_registro)
);

CREATE TABLE silver_carteira (
    id_carteira TEXT PRIMARY KEY NOT NULL,
    nm_carteira TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_carteira(id_artefato, nr_registro)
);

CREATE TABLE silver_operacao (
    id_operacao TEXT PRIMARY KEY NOT NULL,
    id_carteira TEXT NOT NULL REFERENCES silver_carteira(id_carteira),
    id_instrumento TEXT NOT NULL,
    dt_operacao TEXT NOT NULL,
    cd_lado TEXT NOT NULL CHECK (cd_lado IN ('COMPRA', 'VENDA')),
    qt_operacao TEXT NOT NULL,
    vl_preco TEXT NOT NULL,
    cd_moeda TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    FOREIGN KEY (id_instrumento, cd_moeda) REFERENCES silver_instrumento(id_instrumento, cd_moeda),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_operacao(id_artefato, nr_registro)
);

CREATE TABLE silver_posicao (
    id_carteira TEXT NOT NULL REFERENCES silver_carteira(id_carteira),
    id_instrumento TEXT NOT NULL REFERENCES silver_instrumento(id_instrumento),
    dt_posicao TEXT NOT NULL,
    qt_posicao TEXT NOT NULL,
    id_artefato TEXT NOT NULL,
    nr_registro INTEGER NOT NULL,
    PRIMARY KEY (id_carteira, id_instrumento, dt_posicao),
    FOREIGN KEY (id_artefato, nr_registro) REFERENCES bronze_posicao(id_artefato, nr_registro)
);

CREATE VIEW dm_instrumento AS
SELECT id_instrumento, nm_instrumento, cd_classe, cd_moeda, id_artefato, nr_registro FROM silver_instrumento;

CREATE VIEW dm_carteira AS
SELECT id_carteira, nm_carteira, id_artefato, nr_registro FROM silver_carteira;

CREATE VIEW ft_operacao AS
SELECT id_operacao, id_carteira, id_instrumento, dt_operacao, cd_lado, qt_operacao, vl_preco, cd_moeda,
       id_artefato, nr_registro
FROM silver_operacao;

CREATE VIEW ft_posicao AS
SELECT id_carteira, id_instrumento, dt_posicao, qt_posicao, id_artefato, nr_registro FROM silver_posicao;
