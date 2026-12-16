-- DATA-028. Executar por objeto conforme specs/0032-gold-cliente-produto.md.

CREATE SCHEMA gold.cadastro COMMENT 'Dimensoes de clientes e produtos';

CREATE VIEW gold.cadastro.dm_cliente
COMMENT 'Clientes e UFs da publicacao cadastral de 31/03/2026'
AS
SELECT id_cliente, tp_cliente, cd_uf, sg_uf, nm_uf, cd_regiao, nm_regiao,
       id_publicacao, dt_referencia, nr_revisao, id_artefato_cliente, id_artefato_uf
FROM silver.cadastro.cliente_uf
WHERE id_publicacao = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8';

CREATE VIEW gold.cadastro.dm_produto
COMMENT 'Produtos e categorias com linhagem de origem'
AS
SELECT cd_produto, nm_produto, cd_categoria, id_artefato
FROM silver.cadastro.produto;
