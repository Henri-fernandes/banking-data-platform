# DATA-047 — boletos de cobrança

O lote registra boletos, eventos e liquidações informados em três CSVs sintéticos de abril a junho de 2026. Os pagadores vêm da publicação cadastral de 31/03/2026 e as duas contas beneficiárias vêm do cadastro de contas. [Arquitetura](../docs/architecture.md) · [Publicação cadastral](0032-gold-cliente-produto.md) · [Contas](0025-contas-databricks.md)

| Destino previsto | O que uma linha representa | Volume |
| --- | --- | ---: |
| `silver.boletos.boleto` | Um boleto por identificador, com pagador, conta beneficiária, emissão, vencimento nominal, valor nominal e moeda. | 6 |
| `silver.boletos.evento_boleto` | Um evento informado por identificador, com vínculo ao boleto, data e tipo. | 8 |
| `silver.boletos.liquidacao` | Uma liquidação informada por identificador, com boleto, datas de pagamento e liquidação, valor e moeda. | 4 |

O recorte inclui dois boletos sem liquidação registrada e dois pagamentos após o vencimento nominal. A carga valida chaves, referências, moeda, valores positivos e a ordem das datas de emissão, vencimento, pagamento e liquidação. Os eventos preservam seus rótulos, incluindo revisão informada de vencimento. Alteração efetiva do vencimento, multas, juros e conciliação contábil dependem de definições próprias.

`raw.ingestao.boletos` preserva os três CSVs. Bronze e Silver recebem os três objetos nos schemas de boletos. A entrega local usa SQLite e prepara um notebook Serverless. A criação de schemas requer autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/boletos.py
.\.venv\Scripts\python.exe -B scripts/notebook_boletos.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 29/12/2026, na base Git `d2b03d2`, a carga e a releitura de `artifacts/boletos.sqlite3` confirmaram três originais, seis boletos, oito eventos e quatro liquidações. O ensaio em banco temporário conferiu os originais byte a byte, as chaves estrangeiras, os dois boletos sem liquidação e os dois pagamentos após o vencimento nominal. A releitura preservou os bytes do SQLite e dos bancos de referência. Dez entradas inválidas foram recusadas, incluindo cadastro ausente, boleto órfão, valor incompatível, datas fora de ordem e duplicidade. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação para o Databricks Free

O [gerador](../scripts/notebook_boletos.py) verificou o SQLite, preparou sete destinos e compilou o plano `4a65e7df2884d667fb4cdc2767fe12b7d538b89d873f6a4583ff5a829da21bcf`. A checagem simulada confirmou o uso da publicação de clientes e da tabela de contas. O modo padrão gera um notebook de leitura. Para gerar uma versão de escrita após autorização, informe o hash em `--expected-plan-sha256` e um caminho novo em `--output`.

A inspeção inicial no Unity Catalog confirmou `raw.ingestao` e as referências cadastrais. Os schemas `bronze.boletos` e `silver.boletos` e a tabela `raw.ingestao.boletos` estavam ausentes. O warehouse SQL estava em `STOPPED`.

## Publicação no Databricks Free

Em 29/12/2026, após autorização, foram criados os schemas `bronze.boletos` e `silver.boletos`. O notebook Serverless `719681684235929` concluiu a execução avulsa `1057921419702623`, que verificou os cadastros de pagadores e contas, publicou sete tabelas Delta e releu todo o conteúdo. Raw recebeu três originais. Bronze e Silver receberam, em cada camada, seis boletos, oito eventos e quatro liquidações.

A inspeção posterior conferiu os metadados das sete tabelas e o warehouse permaneceu em `STOPPED`. O [catálogo HTML](../docs/catalogo-tabelas.html) inclui os novos objetos. Para consultar eventos e liquidações por boleto, use `id_boleto` e preserve o grão de cada tabela.
