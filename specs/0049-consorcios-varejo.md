# DATA-045 — consórcios de varejo

O lote demonstra o cadastro de grupos e cotas e o registro de assembleias e contemplações. São quatro CSVs sintéticos, com datas de abril a junho de 2026. As cotas usam quatro clientes da publicação cadastral de 31/03/2026. [Arquitetura](../docs/architecture.md) · [Publicação cadastral](0032-gold-cliente-produto.md)

| Destino previsto | O que uma linha representa | Volume |
| --- | --- | ---: |
| `silver.consorcios.grupo` | Um grupo por identificador, com tipo de bem e data de início informada. | 2 |
| `silver.consorcios.cota` | Uma cota por identificador, com grupo, cliente, publicação cadastral e data de adesão. | 6 |
| `silver.consorcios.assembleia` | Uma assembleia por identificador, com grupo e data de realização. | 4 |
| `silver.consorcios.contemplacao` | Uma contemplação registrada por identificador, com cota, assembleia e forma informada. | 4 |

O recorte inclui duas contemplações na mesma assembleia e uma assembleia sem contemplações registradas. A carga confere chaves, cliente, grupo e a referência ao par cota–assembleia. A cota e a assembleia precisam pertencer ao mesmo grupo, e a adesão precisa ser anterior ou igual à data do evento. A ordem das datas entre grupo, cota e assembleia compõe o contrato dos arquivos sintéticos. Sorteio e lance são rótulos recebidos. Critérios de seleção, elegibilidade, parcelas, saldo e cálculo de lances exigem definições próprias.

Os quatro originais ficam em `raw.ingestao.consorcios`. Bronze e Silver recebem os quatro objetos em schemas de consórcios, mantendo artefato e posição da linha. A entrega local usa SQLite e gera um notebook Serverless. A criação dos schemas do Databricks Free exige autorização explícita conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/consorcios.py
.\.venv\Scripts\python.exe -B scripts/notebook_consorcios.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, na base Git `1f56b0a`, a carga e a releitura de `artifacts/consorcios.sqlite3` confirmaram quatro originais, dois grupos, seis cotas, quatro assembleias e quatro contemplações. A conferência em SQLite temporário comparou os bytes dos arquivos, as chaves estrangeiras, a assembleia com dois eventos e a assembleia sem eventos. A releitura preservou o arquivo SQLite e o snapshot de clientes. Nove casos inválidos foram recusados. Incluíram cota ou assembleia ausente, grupo incompatível, data anterior à adesão e par cota–assembleia duplicado. A rejeição por duplicidade do par reverteu a carga temporária. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação no Databricks Free

O [gerador do notebook](../scripts/notebook_consorcios.py) verificou o SQLite e preparou nove destinos. O plano `c5fc52692c0eaa7d661da958fb73c3d5166175346ca4a181727ed705fd36edcf` inclui os quatro clientes e a publicação cadastral de referência. O modo padrão gera um notebook de leitura. Após autorização, a geração para escrita usa o hash revisado em `--expected-plan-sha256` e um caminho novo em `--output`.

A inspeção inicial confirmou `raw.ingestao` e a view cadastral. Os schemas `bronze.consorcios` e `silver.consorcios` e a tabela `raw.ingestao.consorcios` estavam ausentes. O warehouse SQL estava em `STOPPED`.

## Publicação no Databricks Free

Em 28/12/2026, após autorização, foram criados `bronze.consorcios` e `silver.consorcios`. O notebook Serverless `3163814038638383` conferiu os quatro clientes da publicação de referência, criou nove tabelas Delta e reconciliou o conteúdo integral por releitura. Raw recebeu quatro originais. Bronze e Silver receberam, em cada camada, dois grupos, seis cotas, quatro assembleias e quatro contemplações.

A conferência posterior verificou os metadados das nove tabelas, e o warehouse permaneceu em `STOPPED`. Os novos objetos constam no [catálogo HTML](../docs/catalogo-tabelas.html). Para preservar assembleias sem contemplação registrada, consulte `silver.consorcios.assembleia` e use uma junção externa à esquerda por `id_assembleia`.
