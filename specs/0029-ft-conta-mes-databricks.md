# DATA-025 — plano de publicação de ft_conta_mes

Registro histórico do piloto. Consulte a [retirada dos objetos mensais](0030-retirada-piloto-mensal.md).

Base Git `40f6f5f`. O responsável pediu avanço após a validação local da [posição mensal de contas](0028-posicao-mensal-contas.md). O [SQL 010](../sql/databricks/010_ft_conta_mes.sql) prepara a carga inicial de `gold.contas.ft_conta_mes` com três linhas para a publicação fixa de 31/03/2026.

O grão é uma conta por referência de fim de mês. A origem está nas contas, nos titulares, na publicação cadastral e no catálogo de produtos já publicados. O calendário Gold confirma a data do fim do mês. Os registros carregam os artefatos de produto, conta e titularidade e a publicação de clientes. A carga inicial confere explicitamente data e unicidade de `(dt_referencia, id_conta)` pelas três linhas esperadas. Uma chave primária informativa no Delta não substituiria essa conferência. [Restrições em tabelas Databricks](https://docs.databricks.com/aws/en/tables/constraints)

## Sequência operacional proposta

1. Após autorização específica, usar OAuth pessoal e warehouse Free existentes. Conferir host, identidade, estado inicial do warehouse, catálogo `gold` e schema `gold.contas`. Confirmar ausência explícita de `gold.contas.ft_conta_mes`. Colisão ou erro ambíguo interrompe a sessão.
2. Executar a prévia das posições. Conferir os sete campos das três contas contra o protótipo SQLite e exigir uma linha por conta e referência. Conferir também os totais da view existente, duas contas CC e uma POUP. Divergência interrompe antes do DDL.
3. Criar somente a tabela Delta `gold.contas.ft_conta_mes`. Conferir nome, proprietário, formato, assinatura de colunas e marcador `bdp.contas.posicao.version=1`. Executar o INSERT inicial uma vez. Comparar todas as linhas e a linhagem com a prévia, depois reconciliar os totais com a view existente.
4. Repetir somente as duas leituras da tabela para confirmar a releitura. O plano prevê oito declarações. Se começou parado, solicitar parada do warehouse e confirmar STOPPED. Em falha, consultar o estado antes de tentar retomar a operação.

O escopo de escrita fica na tabela nova. O catálogo, o schema e `gold.contas.vw_contas_mes` já existem. A view continua sendo a referência de comparação. As três contas são da posição de março, sem posições cadastradas para meses anteriores.

## Conferência local

Em 15/12/2026, `.\.venv\Scripts\python.exe -B -` executou em SQLite a prévia, a criação, o INSERT e as leituras. Foram adaptados os nomes dos objetos e a cláusula Delta. A primeira simulação mostrou uma ordenação ambígua em `id_conta`, corrigida com o alias da tabela. A simulação final retornou 0. As três linhas e os sete campos coincidiram com o protótipo local. Os totais da tabela e da definição da view coincidiram em 2 CC e 1 POUP, inclusive na releitura. Os três bancos de origem mantiveram os hashes. SHA-256 do SQL `02640c967ec0be8fb8c4e94da28974d739914376a8921103382944292ccb5c84`. Autoavaliação do executor. A execução em Spark e a criação Delta dependem da sessão autorizada.

## Resultado no Databricks

O responsável respondeu “avance” ao pedido específico de execução com OAuth e warehouse Free existentes. A sessão ocorreu em 15/12/2026, das 21:46:53 às 21:48:34 (São Paulo), sobre a main `61c04ae`. O executor local `.\.venv\Scripts\python.exe -B artifacts/data025_execute.py` conferiu o hash do SQL e reconstruiu o resultado esperado em memória a partir dos três bancos abertos em leitura.

A prévia confirmou três posições e a view retornou os totais esperados antes do DDL. A API confirmou a tabela Delta gerenciada, o proprietário, o marcador e a assinatura dos sete campos. A carga e a releitura conferiram os três registros e suas chaves de linhagem. Os totais da tabela bateram com os da view para 31/03/2026, com 2 CC e 1 POUP.

As oito declarações concluíram e o processo retornou 0. O warehouse começou e terminou em STOPPED. Os hashes dos três bancos locais foram preservados. O checkpoint `artifacts/data025-execution.json` mantém os identificadores em diretório ignorado pelo Git. Autoavaliação do executor. O fato contém somente março. O responsável encerrou a periodicidade mensal após o piloto. [Decisão de escopo](0028-posicao-mensal-contas.md)
