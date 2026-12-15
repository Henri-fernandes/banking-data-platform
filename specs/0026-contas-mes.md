# DATA-022 — primeiro recorte de contas por mês

Base Git `eec6bd2`. Após conferir no Databricks que a conta conjunta `CTA-002` tem dois titulares, o responsável pediu avanço. A [DATA-021](0025-contas-databricks.md) publicou uma posição cadastral associada à referência de 31/03/2026. A entrega atual prepara uma consulta de leitura e propõe esse recorte para a futura `gold.contas.vw_contas_mes`.

## Grão, fonte e contagem

Uma linha por data de referência mensal e código de produto. A consulta fixa a publicação cadastral de 31/03/2026. Os vínculos identificam as contas dessa publicação e a contagem usa identificadores distintos de conta. O cadastro de produtos é ligado pelo código e pelo artefato que a conta referencia. O calendário confirma que a referência é fim de mês.

Nesta proposta a conta conjunta é contada uma vez para o seu produto. O recorte por UF depende de uma regra aprovada para contas com titulares em UFs diferentes. A posição de março permite conferir a estrutura. Para publicar uma série mensal, será necessário registrar a posição de conta e produto de cada referência. A data deste lote vem da publicação à qual a titularidade está ligada. Ela representa a referência do recorte, sem servir como data de abertura, movimentação ou vigência da conta.

| Referência | Produto | Contas esperadas |
|---|---|---:|
| 31/03/2026 | CC (Conta corrente) | 2 |
| 31/03/2026 | POUP (Poupança) | 1 |

O [SQL de leitura](../sql/databricks/008_contas_mes.sql) pode ser usado como prévia do recorte. A publicação da view é uma etapa própria, após revisão do grão. Saldo, movimentação e regras financeiras continuam em escopo separado.

## Evidência local

Em 15/12/2026, a conferência com `.\.venv\Scripts\python.exe -B -` retornou 0. O SELECT foi executado em SQLite com os três bancos de referência anexados em leitura, adaptando os nomes qualificados e os aliases de publicação. A consulta retornou 2 contas CC e 1 POUP. A inspeção confirmou quatro vínculos, dois deles na mesma conta `CTA-002`. Os três bancos conservaram os hashes anteriores. Autoavaliação do executor. O SQL publicado nesta entrega ainda aguarda conferência no Databricks.

A [DATA-023](0027-contas-mes-databricks.md) publicou a view no Databricks e confirmou o mesmo resultado de março em duas leituras.
