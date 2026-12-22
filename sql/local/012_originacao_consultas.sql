-- Histórico por proposta e decisão. Preserva a proposta ainda sem decisão.
SELECT p.id_proposta, p.id_cliente, p.cd_modalidade, p.dt_proposta,
       d.id_decisao, d.dt_decisao, d.cd_resultado,
       CASE WHEN EXISTS (
           SELECT 1
           FROM silver_proposta_contrato AS v
           WHERE v.id_proposta = d.id_proposta AND v.id_decisao = d.id_decisao
       ) THEN 1 ELSE 0 END AS fl_decisao_vinculada
FROM silver_proposta AS p
LEFT JOIN silver_decisao AS d ON d.id_proposta = p.id_proposta
ORDER BY p.id_proposta, d.dt_decisao, d.id_decisao;

-- Uma linha por contrato vinculado, com os valores nominais informados.
SELECT v.id_contrato, v.id_proposta, v.id_decisao, p.id_cliente, p.cd_modalidade,
       p.dt_proposta, d.dt_decisao, d.cd_resultado, c.dt_contrato,
       p.vl_solicitado, c.vl_contratado, c.cd_moeda
FROM silver_proposta_contrato AS v
JOIN silver_proposta AS p ON p.id_proposta = v.id_proposta
JOIN silver_decisao AS d ON d.id_decisao = v.id_decisao AND d.id_proposta = v.id_proposta
JOIN credito.ft_contrato AS c ON c.id_contrato = v.id_contrato
ORDER BY v.id_contrato;
