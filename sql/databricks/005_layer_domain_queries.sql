-- Consultas de leitura para o layout em portugues, apos publicacao reconciliada.
-- As tres referencias reutilizam os mesmos 300 clientes; nao sao 900 pessoas.

-- Volume publicado por referencia cadastral.
SELECT dt_referencia,
       COUNT(*) AS qt_registros,
       COUNT(DISTINCT id_cliente) AS qt_clientes
FROM silver.cadastro.cliente_uf
GROUP BY dt_referencia
ORDER BY dt_referencia;

-- Amostra do relacionamento cadastral e geografico.
SELECT dt_referencia, id_cliente, tp_cliente, sg_uf, nm_uf, nm_regiao
FROM silver.cadastro.cliente_uf
ORDER BY dt_referencia, id_cliente
LIMIT 20;

-- Linhagem das publicacoes; os IDs fixam os originais e contratos utilizados.
SELECT dt_referencia, nr_revisao, id_publicacao,
       id_artefato_cliente, id_artefato_uf, hash_contratos
FROM silver.controle.publicacao
ORDER BY dt_referencia, nr_revisao;
