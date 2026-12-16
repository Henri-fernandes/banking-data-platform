-- DATA-025. Executar por etapa conforme specs/0029-ft-conta-mes-databricks.md.

-- 1. Conferir as tres posicoes antes de criar o destino.
WITH vinculos AS (
    SELECT DISTINCT t.id_conta, t.id_artefato, t.id_publicacao_cliente
    FROM silver.cadastro.conta_titular AS t
    WHERE t.id_publicacao_cliente = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
)
SELECT d.dt_data AS dt_referencia, c.id_conta, produto.cd_produto,
       produto.id_artefato AS id_artefato_produto, c.id_artefato AS id_artefato_conta,
       v.id_artefato AS id_artefato_titular, p.id_publicacao AS id_publicacao_cliente
FROM silver.cadastro.conta AS c
LEFT JOIN vinculos AS v ON v.id_conta = c.id_conta
LEFT JOIN silver.controle.publicacao AS p ON p.id_publicacao = v.id_publicacao_cliente
LEFT JOIN silver.cadastro.produto AS produto
    ON produto.cd_produto = c.cd_produto
   AND produto.id_artefato = c.id_artefato_produto
LEFT JOIN gold.auxiliar.dm_data AS d
    ON d.dt_data = p.dt_referencia
   AND d.fl_fim_mes = 1
ORDER BY d.dt_data, c.id_conta;

-- 2. Criar somente apos confirmar ausencia e fonte reconciliada.
CREATE TABLE gold.contas.ft_conta_mes (
    dt_referencia DATE NOT NULL,
    id_conta STRING NOT NULL,
    cd_produto STRING NOT NULL,
    id_artefato_produto STRING NOT NULL,
    id_artefato_conta STRING NOT NULL,
    id_artefato_titular STRING NOT NULL,
    id_publicacao_cliente STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.contas.posicao.version' = '1');

WITH vinculos AS (
    SELECT DISTINCT t.id_conta, t.id_artefato, t.id_publicacao_cliente
    FROM silver.cadastro.conta_titular AS t
    WHERE t.id_publicacao_cliente = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
)
INSERT INTO gold.contas.ft_conta_mes (
    dt_referencia, id_conta, cd_produto, id_artefato_produto, id_artefato_conta,
    id_artefato_titular, id_publicacao_cliente
)
SELECT d.dt_data AS dt_referencia, c.id_conta, produto.cd_produto,
       produto.id_artefato AS id_artefato_produto, c.id_artefato AS id_artefato_conta,
       v.id_artefato AS id_artefato_titular, p.id_publicacao AS id_publicacao_cliente
FROM silver.cadastro.conta AS c
LEFT JOIN vinculos AS v ON v.id_conta = c.id_conta
LEFT JOIN silver.controle.publicacao AS p ON p.id_publicacao = v.id_publicacao_cliente
LEFT JOIN silver.cadastro.produto AS produto
    ON produto.cd_produto = c.cd_produto
   AND produto.id_artefato = c.id_artefato_produto
LEFT JOIN gold.auxiliar.dm_data AS d
    ON d.dt_data = p.dt_referencia
   AND d.fl_fim_mes = 1;

-- 3. Conferir todos os campos e os totais da referencia.
SELECT dt_referencia, id_conta, cd_produto, id_artefato_produto, id_artefato_conta,
       id_artefato_titular, id_publicacao_cliente
FROM gold.contas.ft_conta_mes
ORDER BY dt_referencia, id_conta;

SELECT dt_referencia, cd_produto, COUNT(*) AS qt_contas
FROM gold.contas.ft_conta_mes
GROUP BY dt_referencia, cd_produto
ORDER BY dt_referencia, cd_produto;

SELECT dt_referencia, cd_produto, qt_contas
FROM gold.contas.vw_contas_mes
ORDER BY dt_referencia, cd_produto;
