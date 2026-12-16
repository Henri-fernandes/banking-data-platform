-- DATA-027. Conferir cada vinculo antes de publicar as views.
-- Aceite V1: quatro linhas, uma conta e um cliente publicados por vinculo.

SELECT t.id_conta,
       t.id_cliente,
       t.id_publicacao_cliente,
       c.id_conta AS id_conta_validada,
       g.id_cliente AS id_cliente_validado,
       g.dt_referencia
FROM silver.cadastro.conta_titular AS t
LEFT JOIN silver.cadastro.conta AS c ON c.id_conta = t.id_conta
LEFT JOIN silver.cadastro.cliente_uf AS g
    ON g.id_publicacao = t.id_publicacao_cliente
    AND g.id_cliente = t.id_cliente
ORDER BY t.id_conta, t.id_cliente;
