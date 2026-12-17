# DATA-034 — catálogo e consultas da Gold

Os lotes de cadastro, contas, crédito e mercado já foram publicados. Esta entrega reúne os objetos publicados, seus grãos e chaves e consultas para navegar os dados. O [catálogo da Gold](../docs/catalogo-gold.md) liga cada domínio à sua evidência de publicação. O [kit SQL](../sql/databricks/016_gold_consultas.sql) contém quatro consultas somente leitura.

| Consulta | Grão do resultado | Conferência local |
| --- | --- | ---: |
| Contas e seus registros relacionados | Uma linha por conta | 3 contas, 4 titulares vinculados e 12 movimentos |
| Contratos e seus registros relacionados | Uma linha por contrato | 6 contratos, 18 parcelas, 12 pagamentos, 6 garantias, 4 renegociações e 12 cobranças |
| Séries públicas | Uma linha por série e data | 547 observações, com as unidades de origem |
| Posições de tesouraria | Uma linha por carteira, instrumento e data | 10 posições, com compra e venda disponíveis nas três datas |

As consultas de contas e contratos agregam os registros filhos separadamente antes de combinar as tabelas. Isso preserva a unidade de análise em relações de um para muitos. A consulta de contratos liga o cliente também pela publicação cadastral. A consulta de posições qualifica cada cotação pelo código da série e pela data. O kit trabalha com contagens e valores de origem. O escopo cobre o catálogo e as consultas, com permissões de consumo sob o contrato correspondente.

## Verificação

Em 17/12/2026, na base Git `12a46d8`, `.\.venv\Scripts\python.exe -B -` abriu em leitura os oito snapshots SQLite de referência. A conferência comparou os 21 volumes do catálogo aos lotes locais e executou as quatro consultas com nomes físicos adaptados ao SQLite. O comando retornou 0. Confirmou chaves únicas, as contagens da tabela acima e as duas cotações em todas as dez posições. As consultas SQL ainda precisam de uma execução autorizada no Databricks para confirmar o comportamento remoto. Verificação do executor. A próxima validação, se autorizada, é executar os quatro SELECTs com a identidade de consumo definida.
