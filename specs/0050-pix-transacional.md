# DATA-046 — transferências Pix

O lote demonstra transferências Pix entre duas contas correntes do cadastro já publicado. Três CSVs sintéticos cobrem abril a junho de 2026. [Arquitetura](../docs/architecture.md) · [Contas e titularidade](0031-gold-cadastro-contas.md)

| Destino previsto | O que uma linha representa | Volume |
| --- | --- | ---: |
| `silver.pix.transferencia` | Uma transferência informada por identificador, com contas distintas de origem e destino, data, valor e moeda. | 8 |
| `silver.pix.evento_transferencia` | Um evento informado por identificador, com transferência, data e tipo de processamento. | 10 |
| `silver.pix.devolucao` | Uma devolução informada por identificador, com transferência de origem, data, valor e moeda. | 3 |

Uma transferência pode ter vários eventos e devoluções. O recorte inclui duas devoluções da mesma transferência e um evento de rejeição. A carga valida as contas de origem e destino, as referências à transferência, chaves, moeda, valores positivos e a ordem das datas. Os rótulos de processamento são registros da fonte. Conciliação contábil, regras de liquidação, limites e cálculo de saldo exigem definições próprias.

Os três originais ficam em `raw.ingestao.pix`. Bronze e Silver recebem os três objetos em schemas Pix, com linhagem até o arquivo e a posição do registro. A entrega local usa SQLite e prepara um notebook Serverless. A criação dos schemas no Databricks Free exige autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/pix.py
.\.venv\Scripts\python.exe -B scripts/notebook_pix.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, na base Git `0df4af6`, a carga e a releitura de `artifacts/pix.sqlite3` confirmaram três originais, oito transferências, dez eventos e três devoluções. Em um banco temporário, a conferência confirmou os bytes dos CSVs, as chaves estrangeiras, as duas devoluções da mesma transferência e o evento de rejeição. A releitura preservou o SQLite, e o banco de contas permaneceu idêntico. Dez entradas inválidas foram recusadas, incluindo conta igual, cadastro ausente, transferência órfã, data incompatível, valor inválido e duplicidade. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação no Databricks Free

O [gerador do notebook](../scripts/notebook_pix.py) conferiu o SQLite e preparou sete destinos. O plano `06d830cf9a026296a53c904ca52e6cb68cdd2698fa1a1985f52282f1197562fd` confere o cadastro de contas antes da publicação. O modo padrão gera o notebook de leitura. Após autorização, use o hash revisado em `--expected-plan-sha256` e um caminho novo em `--output` para gerar o notebook de escrita.

A inspeção inicial confirmou `raw.ingestao` e a tabela de contas. Os schemas `bronze.pix` e `silver.pix` e o destino `raw.ingestao.pix` estavam ausentes. O warehouse SQL estava em `STOPPED`.

## Publicação no Databricks Free

Os schemas `bronze.pix` e `silver.pix` foram criados após autorização. Em 29/12/2026, o notebook `3163814038638384` foi executado pelo Serverless em uma execução avulsa da Jobs API, com identificador `316192225282383`. A execução terminou com sucesso após conferir a referência de contas, carregar sete tabelas Delta e reconciliar todos os registros por releitura. Raw recebeu três originais. Bronze e Silver receberam, em cada camada, oito transferências, dez eventos e três devoluções. [Execução avulsa na Jobs API](https://docs.databricks.com/api/jobs/v2/submit-run)

A inspeção posterior conferiu os metadados das sete tabelas e o warehouse permaneceu em `STOPPED`. O [catálogo HTML](../docs/catalogo-tabelas.html) inclui os novos objetos. Para consultar eventos e devoluções por transferência, use `id_transferencia` e preserve o grão de cada tabela.
