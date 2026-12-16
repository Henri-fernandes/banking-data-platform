-- DATA-028. Conferir a publicacao e as referencias das contas e dos titulares.
-- Aceite V1: publicacao 1, titular 4, conta 3. Sem linhas com correspondencias diferentes de 1.

SELECT 'publicacao' AS objeto, p.id_publicacao AS chave, COUNT(*) AS qt_correspondencias
FROM silver.controle.publicacao AS p
WHERE p.id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
  AND p.dt_referencia = '2026-03-31'
  AND p.nr_revisao = 1
GROUP BY p.id_publicacao

UNION ALL

SELECT 'titular', concat(t.id_conta, ':', t.id_cliente), COUNT(c.id_cliente)
FROM gold.contas.conta_titular AS t
LEFT JOIN gold.cadastro.dm_cliente AS c
    ON c.id_cliente = t.id_cliente
    AND c.id_publicacao = t.id_publicacao_cliente
GROUP BY t.id_conta, t.id_cliente

UNION ALL

SELECT 'conta', a.id_conta, COUNT(p.cd_produto)
FROM gold.contas.dm_conta AS a
LEFT JOIN gold.cadastro.dm_produto AS p
    ON p.cd_produto = a.cd_produto
    AND p.id_artefato = a.id_artefato_produto
GROUP BY a.id_conta;
