-- DATA-024. Prototipo SQLite. Anexar contas, produtos e clientes em leitura.
BEGIN;

CREATE TABLE ft_conta_mes (
    dt_referencia TEXT NOT NULL
        CHECK (date(dt_referencia, 'start of month', '+1 month', '-1 day') IS dt_referencia),
    id_conta TEXT NOT NULL,
    cd_produto TEXT NOT NULL,
    id_artefato_produto TEXT NOT NULL,
    id_artefato_conta TEXT NOT NULL,
    id_artefato_titular TEXT NOT NULL,
    id_publicacao_cliente TEXT NOT NULL,
    PRIMARY KEY (dt_referencia, id_conta)
);

-- Deduplicar titulares no grao da conta e da publicacao.
WITH vinculos AS (
    SELECT DISTINCT t.id_conta, t.id_artefato, t.id_publicacao_cliente
    FROM contas.silver_conta_titular AS t
    WHERE t.id_publicacao_cliente = '1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8'
)
INSERT INTO ft_conta_mes
SELECT d.dt_data, c.id_conta, produto.cd_produto, produto.id_artefato,
       c.id_artefato, v.id_artefato, p.release_id
FROM contas.silver_conta AS c
LEFT JOIN vinculos AS v ON v.id_conta = c.id_conta
LEFT JOIN clientes.dataset_release AS p ON p.release_id = v.id_publicacao_cliente
LEFT JOIN produtos.silver_produto AS produto
    ON produto.cd_produto = c.cd_produto
   AND produto.id_artefato = c.id_artefato_produto
LEFT JOIN produtos.dm_data AS d
    ON d.dt_data = p.reference_date
   AND d.fl_fim_mes = 1;

COMMIT;
