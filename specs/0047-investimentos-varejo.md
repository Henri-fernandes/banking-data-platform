# DATA-043 — aplicações e resgates de varejo

O lote acrescenta investimentos de varejo à plataforma. Os três arquivos sintéticos cobrem abril a junho de 2026. As aplicações referenciam quatro clientes da publicação cadastral de 31/03/2026. [Arquitetura](../docs/architecture.md) · [Publicação cadastral](0032-gold-cliente-produto.md)

| Destino previsto | O que representa | Volume |
| --- | --- | ---: |
| `silver.investimentos.produto` | Um produto por código. O fixture inclui CDB prefixado e pós-fixado. | 2 |
| `silver.investimentos.aplicacao` | Uma aplicação por identificador, com cliente, publicação, produto, data e valor informado em BRL. | 6 |
| `silver.investimentos.resgate` | Um evento de resgate por identificador, com aplicação, data e valor informado em BRL. | 5 |

Uma aplicação pode ter vários resgates. No fixture, `APL-001` tem dois eventos. Cada evento mantém seu próprio valor. O aceite exige chaves únicas, clientes e produtos válidos, resgate associado a uma aplicação existente e data igual ou posterior à aplicação. Os valores positivos pertencem ao contrato dos arquivos de demonstração. Remuneração, tributação, liquidez e posição de carteira requerem definições de negócio.

O modelo prevê `raw.ingestao.investimentos` com os três arquivos e tabelas de mesmo nome em `bronze.investimentos` e `silver.investimentos`. A entrega local usa CSV, SQLite e um plano de publicação Serverless. A criação dos schemas e a carga no Databricks Free exigem autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/investimentos.py
.\.venv\Scripts\python.exe -B scripts/notebook_investimentos.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, sobre a base Git `6023b37`, a carga e a releitura de `artifacts/investimentos.sqlite3` retornaram três originais, dois produtos, seis aplicações e cinco resgates. Em um banco temporário, a releitura preservou os bytes do SQLite. A verificação conferiu o conteúdo binário dos três CSVs, as chaves estrangeiras, os cinco vínculos com aplicações, os dois eventos de `APL-001` e a integridade da base de clientes. O ensaio recusou oito entradas por cliente ou produto ausente, aplicação inexistente, duplicidade, data anterior à aplicação, moeda inválida ou valor incompatível. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação para o Databricks Free

O [gerador do notebook](../scripts/notebook_investimentos.py) reconcilia o SQLite e prepara sete destinos. O plano `e07c113d504397183e53cab3627ae1404adb18c30d181727203a9107b44719d0` inclui a conferência dos quatro clientes em `gold.cadastro.dm_cliente` para a publicação cadastral usada no lote. O gerador usa leitura por padrão. Com autorização, informe o hash revisado em `--expected-plan-sha256` e um caminho novo em `--output` para gerar a versão de escrita.

A inspeção inicial de metadados confirmou `raw.ingestao` e a view de referência. Os schemas `bronze.investimentos` e `silver.investimentos` e a tabela `raw.ingestao.investimentos` estavam ausentes. O warehouse SQL estava em `STOPPED`.

## Publicação no Databricks Free

Em 28/12/2026, após autorização, foram criados os schemas `bronze.investimentos` e `silver.investimentos`. O notebook Serverless `3163814038638381` conferiu os quatro clientes da publicação de referência, criou e carregou sete tabelas Delta e reconciliou os registros em uma segunda passagem somente leitura. Raw recebeu três originais. Bronze e Silver receberam, em cada camada, dois produtos, seis aplicações e cinco resgates.

A inspeção posterior confirmou os metadados das sete tabelas e o warehouse permaneceu em `STOPPED`. O [catálogo HTML](../docs/catalogo-tabelas.html) inclui os novos objetos. Para consultar aplicações e resgates, use `id_aplicacao` e preserve a relação de uma aplicação para vários eventos.
