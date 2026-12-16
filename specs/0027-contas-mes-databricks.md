# DATA-023 — plano de publicação de vw_contas_mes

Registro histórico do piloto. Consulte a [retirada dos objetos mensais](0030-retirada-piloto-mensal.md).

Base Git `e1786bd`. O responsável pediu avanço após a prévia da [DATA-022](0026-contas-mes.md). O [DDL](../sql/databricks/009_contas_mes_view.sql) prepara a view `gold.contas.vw_contas_mes` para a posição de 31/03/2026, com uma linha por referência e produto. O resultado esperado é de duas contas CC e uma POUP. A ordem é definida na consulta à view.

1. Após autorização específica, usar o OAuth pessoal e o warehouse Free existentes. Conferir host, identidade, estado inicial do warehouse e o catálogo Gold publicado pela DATA-019. Confirmar a ausência explícita da view. Se `gold.contas` existir, conferir nome e proprietário. Colisão ou resposta ambígua interrompe a operação.
2. Executar o [SELECT 008](../sql/databricks/008_contas_mes.sql) antes do DDL. Conferir data, códigos, nomes e contagens contra as duas linhas verificadas localmente. Divergência interrompe antes da criação.
3. Criar `gold.contas` somente se ausente. Criar `gold.contas.vw_contas_mes` com o SQL aprovado. Conferir nome, proprietário, tipo VIEW, projeção e definição. Ler o resultado ordenado duas vezes e comparar as duas leituras com a prévia.
4. Registrar declarações e resultados. Se o warehouse começou parado, solicitar parada e confirmar STOPPED. A publicação usa o schema e a view como únicos destinos possíveis de criação. A sessão não inclui grants, upgrades ou alteração de tabelas.

O grão permanece restrito à publicação de março. Série histórica e atribuição de UF seguem como decisões separadas. Aceite remoto depende de provar que a mesma referência retorna exatamente 2 CC e 1 POUP. Qualquer falha fica registrada para revisão antes de uma nova tentativa.

A conferência local com `.\.venv\Scripts\python.exe -B -` retornou 0. A definição é equivalente ao SELECT 008, com ordenação apenas na consulta final. A simulação criou uma view temporária no SQLite em memória e retornou as duas linhas esperadas nas duas leituras. Os três bancos de origem foram abertos em leitura e mantiveram os hashes. SHA-256 do DDL `84d89775c91b8a43522b0d5a38ed07c2b671d2d5290d9a0673cebbd967ff8c56`. Autoavaliação do executor. As verificações no Databricks estão previstas para a sessão autorizada.

## Resultado no Databricks

O responsável respondeu “sim” ao pedido específico de execução com OAuth e warehouse Free existentes. A sessão ocorreu em 15/12/2026, das 13:32:49 às 13:33:16 (São Paulo), sobre a main `30b730d`.

A execução por `.\.venv\Scripts\python.exe -B artifacts/data023_execute.py` verificou os hashes do DDL e da consulta de prévia antes de autenticar. A prévia confirmou duas linhas. O schema `gold.contas` estava ausente e foi criado, seguido da view `gold.contas.vw_contas_mes`. A API confirmou nome, proprietário, tipo VIEW, projeção e definição. A ordem foi aplicada nos SELECTs de leitura.

As cinco declarações concluíram. A prévia e as duas leituras da view devolveram exatamente `CC = 2` e `POUP = 1`, na referência de 31/03/2026. O processo retornou 0 e confirmou warehouse inicial e final em STOPPED. Os identificadores constam de `artifacts/data023-execution.json`, ignorado pelo Git. Autoavaliação do executor. A view publicada cobre somente a posição de março. Séries mensais exigem uma posição para cada referência.

A [DATA-024](0028-posicao-mensal-contas.md) confere localmente o grão da posição mensal e a linhagem necessária para adicionar referências.
