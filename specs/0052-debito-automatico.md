# DATA-048 — débito automático

O lote demonstra a consulta de autorizações, agendamentos e ocorrências de débito automático. Três CSVs sintéticos cobrem abril a junho de 2026 e referenciam dois vínculos de conta e titular já publicados. [Arquitetura](../docs/architecture.md) · [Contas e titularidade](0031-gold-cadastro-contas.md)

| Destino previsto | O que uma linha representa | Volume |
| --- | --- | ---: |
| `silver.debito_automatico.autorizacao` | Uma autorização registrada por identificador, com titular, conta, publicação cadastral, data e código de convênio. | 4 |
| `silver.debito_automatico.agendamento` | Um agendamento por identificador, com autorização, data prevista, valor informado e moeda. | 8 |
| `silver.debito_automatico.ocorrencia` | Uma ocorrência informada por identificador, com agendamento, data e tipo. | 10 |

A carga verifica chaves, vínculos, valor positivo, moeda e a ordem entre a autorização e as datas dos registros dependentes. O fixture preserva ocorrências anteriores à data prevista, um agendamento sem ocorrência e uma sequência de recusa e processamento informado. Moras, disponibilidade de saldo, reprocessamento automático e regras de lançamento exigem definições próprias.

`raw.ingestao.debito_automatico` preserva os originais. Bronze e Silver recebem os três objetos nos schemas de débito automático. A entrega local usa SQLite e prepara o notebook Serverless. A criação dos schemas no Databricks Free exige autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/debito_automatico.py
.\.venv\Scripts\python.exe -B scripts/notebook_debito_automatico.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 29/12/2026, na base Git `c0b1942`, a carga e a releitura de `artifacts/debito_automatico.sqlite3` confirmaram três originais, quatro autorizações, oito agendamentos e dez ocorrências. Em um SQLite temporário, foram conferidos os CSVs byte a byte, as chaves estrangeiras, os eventos anteriores à data prevista, o agendamento sem ocorrência e a sequência de recusa e processamento. A releitura preservou os bytes do SQLite e da referência de contas. Nove entradas inválidas foram recusadas, incluindo titularidade ausente, referências órfãs, datas incompatíveis, moeda inválida e duplicidade. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação para o Databricks Free

O [gerador](../scripts/notebook_debito_automatico.py) verificou o SQLite e compilou o plano de sete destinos `fd2f4fe228d9284676b76b2a2be6e1d3db5b52ce00a54491b3c4d3ea8ddae91f`. A checagem simulada confirmou o uso da publicação cadastral e dos vínculos de titularidade. O modo padrão gera um notebook de leitura. Para preparar a escrita após autorização, informe o hash em `--expected-plan-sha256` e um caminho novo em `--output`.

A inspeção inicial confirmou `raw.ingestao` e a tabela de titularidade. Os schemas `bronze.debito_automatico` e `silver.debito_automatico` e a tabela `raw.ingestao.debito_automatico` estavam ausentes. O warehouse SQL estava em `STOPPED`. A publicação depende da autorização para criar os schemas.
