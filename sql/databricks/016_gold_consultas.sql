-- Contas. Uma linha por conta, com a titularidade e os movimentos contados separadamente.
WITH titulares AS (
    SELECT id_conta, COUNT(*) AS qt_titulares
    FROM gold.contas.conta_titular
    GROUP BY id_conta
), movimentos AS (
    SELECT id_conta, COUNT(*) AS qt_movimentos
    FROM gold.contas.ft_movimento
    GROUP BY id_conta
)
SELECT c.id_conta, c.cd_produto, c.nm_produto,
       COALESCE(t.qt_titulares, 0) AS qt_titulares,
       COALESCE(m.qt_movimentos, 0) AS qt_movimentos
FROM gold.contas.dm_conta AS c
LEFT JOIN titulares AS t ON t.id_conta = c.id_conta
LEFT JOIN movimentos AS m ON m.id_conta = c.id_conta
ORDER BY c.id_conta;

-- Crédito. Uma linha por contrato com os registros de origem contados por contrato.
WITH parcelas AS (
    SELECT id_contrato, COUNT(*) AS qt_parcelas
    FROM gold.credito.ft_parcela
    GROUP BY id_contrato
), pagamentos AS (
    SELECT p.id_contrato, COUNT(*) AS qt_pagamentos
    FROM gold.credito.ft_pagamento AS e
    JOIN gold.credito.ft_parcela AS p ON p.id_parcela = e.id_parcela
    GROUP BY p.id_contrato
), garantias AS (
    SELECT id_contrato, COUNT(*) AS qt_garantias
    FROM gold.credito.ft_garantia
    GROUP BY id_contrato
), renegociacoes AS (
    SELECT id_contrato, COUNT(*) AS qt_renegociacoes
    FROM gold.credito.ft_renegociacao
    GROUP BY id_contrato
), cobrancas AS (
    SELECT p.id_contrato, COUNT(*) AS qt_cobrancas
    FROM gold.credito.ft_cobranca AS e
    JOIN gold.credito.ft_parcela AS p ON p.id_parcela = e.id_parcela
    GROUP BY p.id_contrato
)
SELECT c.id_contrato, c.id_cliente, cli.tp_cliente, m.nm_modalidade,
       COALESCE(p.qt_parcelas, 0) AS qt_parcelas,
       COALESCE(pg.qt_pagamentos, 0) AS qt_pagamentos,
       COALESCE(g.qt_garantias, 0) AS qt_garantias,
       COALESCE(r.qt_renegociacoes, 0) AS qt_renegociacoes,
       COALESCE(cb.qt_cobrancas, 0) AS qt_cobrancas
FROM gold.credito.ft_contrato AS c
JOIN gold.cadastro.dm_cliente AS cli
    ON cli.id_cliente = c.id_cliente AND cli.id_publicacao = c.id_publicacao_cliente
JOIN gold.credito.dm_modalidade AS m ON m.cd_modalidade = c.cd_modalidade
LEFT JOIN parcelas AS p ON p.id_contrato = c.id_contrato
LEFT JOIN pagamentos AS pg ON pg.id_contrato = c.id_contrato
LEFT JOIN garantias AS g ON g.id_contrato = c.id_contrato
LEFT JOIN renegociacoes AS r ON r.id_contrato = c.id_contrato
LEFT JOIN cobrancas AS cb ON cb.id_contrato = c.id_contrato
ORDER BY c.id_contrato;

-- Séries públicas. Uma linha por série e data com a unidade de origem.
WITH observacoes AS (
    SELECT cd_serie, dt_referencia, vl_observado FROM gold.mercado.ft_cambio
    UNION ALL
    SELECT cd_serie, dt_referencia, vl_observado FROM gold.mercado.ft_juros
)
SELECT o.dt_referencia, o.cd_serie, s.nm_serie, s.cd_unidade, o.vl_observado
FROM observacoes AS o
JOIN gold.mercado.dm_serie AS s ON s.cd_serie = o.cd_serie
ORDER BY o.dt_referencia, o.cd_serie;

-- Posições de tesouraria com as duas referências de câmbio consultadas por data.
SELECT p.dt_posicao, p.id_carteira, c.nm_carteira, p.id_instrumento, i.nm_instrumento,
       i.cd_moeda, p.qt_posicao, compra.vl_observado AS vl_cambio_compra,
       venda.vl_observado AS vl_cambio_venda
FROM gold.mercado.ft_posicao AS p
JOIN gold.mercado.dm_carteira AS c ON c.id_carteira = p.id_carteira
JOIN gold.mercado.dm_instrumento AS i ON i.id_instrumento = p.id_instrumento
LEFT JOIN gold.mercado.ft_cambio AS compra ON compra.dt_referencia = p.dt_posicao AND compra.cd_serie = 10813
LEFT JOIN gold.mercado.ft_cambio AS venda ON venda.dt_referencia = p.dt_posicao AND venda.cd_serie = 1
ORDER BY p.dt_posicao, p.id_carteira, p.id_instrumento;
