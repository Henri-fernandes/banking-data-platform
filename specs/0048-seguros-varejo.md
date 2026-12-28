# DATA-044 — apólices e avisos de sinistro

O lote demonstra seguros de varejo com três CSVs sintéticos e datas de abril a junho de 2026. As apólices referenciam quatro clientes da publicação cadastral de 31/03/2026. [Arquitetura](../docs/architecture.md) · [Publicação cadastral](0032-gold-cliente-produto.md)

| Destino previsto | O que uma linha representa | Volume |
| --- | --- | ---: |
| `silver.seguros.produto` | Um produto por código, residencial ou vida. | 2 |
| `silver.seguros.apolice` | Uma apólice por identificador, com produto, cliente, publicação cadastral e vigência. | 6 |
| `silver.seguros.sinistro` | Um aviso de sinistro por identificador, com apólice, tipo, data de ocorrência e data de aviso. | 5 |

O fixture inclui dois avisos para a mesma apólice e um aviso após o fim da vigência para uma ocorrência na data final. As validações conferem chaves, cliente, produto, apólice, ordem das datas de vigência e ordem entre ocorrência e aviso. Os registros preservam as datas informadas. Cobertura, elegibilidade, exigências de prazo e indenização requerem definição de negócio.

O desenho usa `raw.ingestao.seguros` para os originais e as três tabelas em `bronze.seguros` e `silver.seguros`. A entrega local usa SQLite e prepara o notebook Serverless. A criação dos schemas exige autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/seguros.py
.\.venv\Scripts\python.exe -B scripts/notebook_seguros.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, na base Git `14ec9fd`, a carga e a releitura de `artifacts/seguros.sqlite3` confirmaram três originais, dois produtos, seis apólices e cinco avisos. O ensaio em banco temporário conferiu os bytes dos CSVs e do SQLite após a releitura, as chaves estrangeiras, os dois avisos da mesma apólice e o aviso posterior à vigência. O snapshot cadastral permaneceu idêntico. As oito entradas inválidas incluíram titular ou produto ausente, vigência invertida, apólice inexistente, aviso anterior à ocorrência, código de tipo fora do formato, duplicidade e data fora do recorte. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação no Databricks Free

O [gerador do notebook](../scripts/notebook_seguros.py) conferiu o SQLite e preparou sete destinos. O plano determinístico `c47783b75d5c90471bf34672f01987926904c95d6c932bc741a44fd3f226f473` verifica os quatro clientes na publicação usada pelo lote. O comando padrão gera a versão de leitura. Para gerar a versão de escrita após autorização, use `--expected-plan-sha256` com o hash revisado e `--output` com um caminho novo.

A inspeção inicial confirmou `raw.ingestao` e a view cadastral. Os schemas `bronze.seguros` e `silver.seguros` e a tabela `raw.ingestao.seguros` estavam ausentes. O warehouse SQL estava em `STOPPED`.

## Publicação no Databricks Free

Em 28/12/2026, após autorização, foram criados `bronze.seguros` e `silver.seguros`. O notebook Serverless `3163814038638382` conferiu os quatro clientes da publicação de referência, criou sete tabelas Delta e reconciliou todos os registros por releitura. Raw recebeu três originais. Bronze e Silver receberam, em cada camada, dois produtos, seis apólices e cinco avisos.

A conferência posterior confirmou os metadados das sete tabelas e o warehouse permaneceu em `STOPPED`. O [catálogo HTML](../docs/catalogo-tabelas.html) inclui os novos objetos. Para consultar os avisos de uma apólice, use `id_apolice` e preserve a relação de uma apólice para vários avisos.
