# DATA-024 — posição mensal de contas

Base Git `3c883c5`. O responsável pediu avanço após conferir a [view de contas por mês](0027-contas-mes-databricks.md). Esta entrega prepara localmente o grão que permitirá estender a contagem para outras referências.

O destino proposto é `gold.contas.ft_conta_mes`. Cada linha registra uma conta observada na posição do fim do mês, com chave `(dt_referencia, id_conta)`. A linha conserva o código e o artefato do produto, os artefatos de conta e titularidade e o identificador da publicação de clientes. A combinação permite rastrear a conta ao lote publicado. Titularidade é usada para identificar a publicação e a linhagem da conta. Uma conta com dois titulares continua ocupando uma linha por mês. A contagem por produto e mês é a contagem dessas linhas.

O primeiro lote usa somente a posição já publicada em 31/03/2026. Janeiro e fevereiro no calendário seguem disponíveis para futuras posições de conta. Cadastro de clientes em um mês e presença de uma data no calendário são insuficientes para afirmar que uma conta constava naquela posição. A referência descreve o recorte e não é usada como data de abertura ou vigência. Movimentações, saldos e atribuição de UF continuam em escopo próprio.

O [SQL local](../sql/local/005_posicao_conta.sql) materializa o protótipo SQLite. A execução anexa os bancos `contas.sqlite3`, `produtos_calendario.sqlite3` e `customer_geography_scale_pilot.sqlite3` em modo de leitura com os aliases `contas`, `produtos` e `clientes`. O aceite compara as três contas e sua linhagem com o lote de origem, confere 2 CC e 1 POUP e usa uma transação descartada para provar a chave entre meses e a recusa da duplicata na mesma referência.

Próxima etapa proposta: obter posições adicionais com conta, produto e linhagem por referência. A projeção local da posição de março e a view existente são as referências para reconciliar a futura carga. Publicação no Databricks depende de plano e autorização específicos.

## Conferência local

Em 15/12/2026, a execução com `.\.venv\Scripts\python.exe -B -` retornou 0. O SQL criou três posições num SQLite em memória, confirmou toda a linhagem contra a origem e reproduziu duas contas CC e uma POUP em março. `CTA-002` apareceu uma vez. Uma linha fictícia de fevereiro para testar a chave foi revertida. Duplicata na mesma referência e data fora de fim de mês foram recusadas. A ausência de produto ou calendário fez a carga falhar e o rollback removeu a tabela incompleta. Os hashes dos três bancos foram preservados. Autoavaliação do executor. A execução cobre SQLite. A tabela proposta aguarda preparação e autorização no Databricks.

A [DATA-025](0029-ft-conta-mes-databricks.md) publicou as três posições de março no Databricks e conferiu a linhagem e os totais da view existente.
