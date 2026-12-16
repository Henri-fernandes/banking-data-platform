-- DATA-027. Executar por objeto conforme specs/0031-gold-cadastro-contas.md.

CREATE VIEW gold.contas.dm_conta
COMMENT 'Cadastro de contas com produto e linhagem de origem'
AS
SELECT c.id_conta,
       c.cd_produto,
       p.nm_produto,
       p.cd_categoria,
       c.id_artefato,
       c.id_artefato_produto
FROM silver.cadastro.conta AS c
LEFT JOIN silver.cadastro.produto AS p
    ON p.cd_produto = c.cd_produto
    AND p.id_artefato = c.id_artefato_produto;

CREATE VIEW gold.contas.conta_titular
COMMENT 'Vinculos entre contas e clientes com publicacao cadastral de origem'
AS
SELECT id_conta, id_cliente, id_publicacao_cliente, id_artefato
FROM silver.cadastro.conta_titular;
