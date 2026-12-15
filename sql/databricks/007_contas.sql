-- DATA-021. Executar por etapa conforme specs/0025-contas-databricks.md.

-- 1. Conferir as referencias antes do DDL.

SELECT cd_produto, nm_produto, cd_categoria, id_artefato
FROM silver.cadastro.produto WHERE cd_produto IN ('CC', 'POUP') ORDER BY cd_produto;

SELECT id_publicacao, dt_referencia, nr_revisao
FROM silver.controle.publicacao WHERE id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8';

SELECT id_publicacao, dt_referencia, id_cliente
FROM silver.cadastro.cliente_uf WHERE id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
AND id_cliente IN ('DEMO-001', 'DEMO-002', 'DEMO-003') ORDER BY id_cliente;

-- 2. Criar destinos apos confirmar ausencia explicita.

CREATE TABLE raw.ingestao.conta (
    id_artefato STRING NOT NULL,
    cd_fonte STRING NOT NULL,
    hash_sha256 STRING NOT NULL,
    qt_bytes BIGINT NOT NULL,
    conteudo BINARY NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.version' = '1');

CREATE TABLE bronze.cadastro.conta (
    id_artefato STRING NOT NULL,
    id_conta STRING NOT NULL,
    cd_produto STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.version' = '1');

CREATE TABLE bronze.cadastro.conta_titular (
    id_artefato STRING NOT NULL,
    id_conta STRING NOT NULL,
    id_cliente STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.version' = '1');

CREATE TABLE silver.cadastro.conta (
    id_conta STRING NOT NULL,
    cd_produto STRING NOT NULL,
    id_artefato_produto STRING NOT NULL,
    id_artefato STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.version' = '1');

CREATE TABLE silver.cadastro.conta_titular (
    id_conta STRING NOT NULL,
    id_cliente STRING NOT NULL,
    id_publicacao_cliente STRING NOT NULL,
    id_artefato STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.version' = '1');

-- 3. Gravar e conferir RAW e Bronze.

INSERT INTO raw.ingestao.conta VALUES
    ('19f3ba2a23fc0846302b33d5daff3f3e7f9de339561691a00d9fcfdde565563a', 'synthetic.conta.v1', '2921fdf56c98ee6e56eb9d978f05371b619df510d223aa1bd0eb594339a657b6', 55, unhex('69645f636f6e74612c63645f70726f6475746f0a4354412d3030312c43430a4354412d3030322c504f55500a4354412d3030332c43430a')),
    ('7fce68e123742bfd3d6131c9abcba40ce3defba1552493b918169bed06b556c7', 'synthetic.conta_titular.v1', '2af9b2a4d6b04b333f41c076f29d0fabc362e133ff4e78d738a439333154f29c', 88, unhex('69645f636f6e74612c69645f636c69656e74650a4354412d3030312c44454d4f2d3030310a4354412d3030322c44454d4f2d3030310a4354412d3030322c44454d4f2d3030330a4354412d3030332c44454d4f2d3030320a'));

INSERT INTO bronze.cadastro.conta VALUES
    ('19f3ba2a23fc0846302b33d5daff3f3e7f9de339561691a00d9fcfdde565563a', 'CTA-001', 'CC'),
    ('19f3ba2a23fc0846302b33d5daff3f3e7f9de339561691a00d9fcfdde565563a', 'CTA-002', 'POUP'),
    ('19f3ba2a23fc0846302b33d5daff3f3e7f9de339561691a00d9fcfdde565563a', 'CTA-003', 'CC');

INSERT INTO bronze.cadastro.conta_titular VALUES
    ('7fce68e123742bfd3d6131c9abcba40ce3defba1552493b918169bed06b556c7', 'CTA-001', 'DEMO-001'),
    ('7fce68e123742bfd3d6131c9abcba40ce3defba1552493b918169bed06b556c7', 'CTA-002', 'DEMO-001'),
    ('7fce68e123742bfd3d6131c9abcba40ce3defba1552493b918169bed06b556c7', 'CTA-002', 'DEMO-003'),
    ('7fce68e123742bfd3d6131c9abcba40ce3defba1552493b918169bed06b556c7', 'CTA-003', 'DEMO-002');

SELECT id_artefato, cd_fonte, hash_sha256, qt_bytes, lower(hex(conteudo)) AS conteudo_hex
FROM raw.ingestao.conta ORDER BY id_artefato;

SELECT id_artefato, id_conta, cd_produto
FROM bronze.cadastro.conta ORDER BY id_conta;

SELECT id_artefato, id_conta, id_cliente
FROM bronze.cadastro.conta_titular ORDER BY id_conta, id_cliente;

-- 4. Publicar Silver apos conferir RAW e Bronze.

INSERT INTO silver.cadastro.conta
SELECT c.id_conta, c.cd_produto, p.id_artefato, c.id_artefato
FROM bronze.cadastro.conta AS c
JOIN silver.cadastro.produto AS p ON p.cd_produto = c.cd_produto;

INSERT INTO silver.cadastro.conta_titular
SELECT t.id_conta, t.id_cliente, cli.id_publicacao, t.id_artefato
FROM bronze.cadastro.conta_titular AS t
JOIN silver.cadastro.conta AS c ON c.id_conta = t.id_conta
JOIN silver.cadastro.cliente_uf AS cli ON cli.id_cliente = t.id_cliente
WHERE cli.id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8';

SELECT id_conta, cd_produto, id_artefato_produto, id_artefato
FROM silver.cadastro.conta ORDER BY id_conta;

SELECT id_conta, id_cliente, id_publicacao_cliente, id_artefato
FROM silver.cadastro.conta_titular ORDER BY id_conta, id_cliente;
