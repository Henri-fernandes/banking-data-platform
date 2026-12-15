# DATA-020 — contas e titularidade

O responsável confirmou o avanço para contas e titularidade após conferir produtos e calendário no Databricks. A entrega é local e usa os códigos de produto publicados na [DATA-019](0023-produtos-databricks.md) e os clientes sintéticos do [lote B](0020-layer-domain-execution.md).

| Destino proposto | Grão | Vínculo |
|---|---|---|
| `silver.cadastro.conta` | Uma linha por `id_conta` no lote | Código de produto e identidade do artefato de produtos conferido. |
| `silver.cadastro.conta_titular` | Uma linha por par `id_conta` e `id_cliente` | Identificador da conta e publicação cadastral em que o cliente foi conferido. |

O lote de demonstração contém três contas, quatro vínculos, dois produtos e três clientes distintos. Uma conta tem dois titulares e um cliente participa de duas contas. Esses casos exercitam a cardinalidade do modelo. A data de 31/03/2026 fixa a referência do cadastro usado para conferir os titulares. Este recorte representa uma posição cadastral, com vigência, movimentações e regras financeiras reservadas a demandas próprias.

Os CSVs versionados ficam em `fixtures/contas`. O SQLite preserva os dois originais em RAW e os registros interpretados em Bronze, depois publica as duas tabelas Silver em uma transação. O carregador valida as referências antes de gravar, recusa contas sem titular e chaves duplicadas e compara todas as linhas no replay, incluindo os bytes dos originais. Uma entrada diferente exige outro banco nesta versão. A execução Databricks depende de plano e autorização próprios.

## Execução local

Com os bancos de produtos e de clientes do lote B preparados, execute `.\.venv\Scripts\python.exe -B scripts/contas.py` na raiz. O destino é `artifacts/contas.sqlite3`. O [carregador](../scripts/contas.py) abre os bancos de referência em leitura e grava `silver_conta` e `silver_conta_titular` no banco novo.

Em 15/12/2026, a carga e o replay retornaram 0. Uma conferência com o Python do projeto em banco temporário comprovou três contas, quatro vínculos, três clientes distintos, um vínculo de titularidade conjunta com dois titulares e os bytes dos dois CSVs preservados. O replay preservou os bytes do banco. Sete casos foram recusados: conta duplicada, par conta-cliente duplicado, produto desconhecido, cliente desconhecido, conta desconhecida, conta sem titular e lote divergente. Após essas recusas, o banco e as duas referências conservaram os hashes anteriores. A identidade da publicação cadastral de 31/03/2026 ficou registrada em todos os vínculos. Autoavaliação do executor, com resultados locais.

A [DATA-021](0025-contas-databricks.md) publicou o mesmo lote no Databricks e reconciliou chaves, vínculos e linhagem. Contas mensais, movimentos, saldos e datamarts continuam dependendo de grãos e regras aprovados.
