-- DATA-022. Leitura do lote cadastral de 31/03/2026.
WITH contas_publicadas AS (
    SELECT DISTINCT t.id_conta, p.dt_referencia
    FROM silver.cadastro.conta_titular AS t
    JOIN silver.controle.publicacao AS p
      ON p.id_publicacao = t.id_publicacao_cliente
    WHERE p.id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
)
SELECT d.dt_data AS dt_referencia,
       produto.cd_produto,
       produto.nm_produto,
       COUNT(DISTINCT conta.id_conta) AS qt_contas
FROM contas_publicadas AS publicacao
JOIN silver.cadastro.conta AS conta
  ON conta.id_conta = publicacao.id_conta
JOIN silver.cadastro.produto AS produto
  ON produto.cd_produto = conta.cd_produto
 AND produto.id_artefato = conta.id_artefato_produto
JOIN gold.auxiliar.dm_data AS d
  ON d.dt_data = publicacao.dt_referencia
 AND d.fl_fim_mes = 1
GROUP BY d.dt_data, produto.cd_produto, produto.nm_produto
ORDER BY d.dt_data, produto.cd_produto;
