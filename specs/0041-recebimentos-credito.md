# DATA-037 — recebimentos e alocações de crédito

Proposta de 22/12/2026, aprovada para implementação local. A [base de crédito](0034-base-credito.md) registra pagamentos por parcela. O lote acrescenta a identificação do recebimento original e o vínculo com os pagamentos registrados. Isso permite consultar um único recebimento associado a mais de uma parcela ou a mais de um lançamento da mesma parcela.

## Fonte e recorte

Dois CSVs sintéticos, de abril a junho de 2026, usariam os seis contratos e 12 pagamentos existentes. Os novos arquivos trazem a origem e o vínculo explícito. Os identificadores, datas e valores do lote publicado são preservados.

| Tabela Silver proposta | Grão e chave | Conteúdo |
| --- | --- | --- |
| `silver.credito.recebimento` | Um recebimento informado, chave `id_recebimento`. | 10 registros com contrato, data do recebimento, valor em `DECIMAL(18,2)` e moeda. |
| `silver.credito.alocacao` | Um vínculo por pagamento do recorte, chave `id_pagamento`. | 12 registros com `id_recebimento` e `id_pagamento`. Parcela, data da alocação e valor vêm do pagamento já publicado. |

O recebimento pode ter várias alocações. O pagamento leva à parcela, e a parcela leva ao contrato. Nos dois arquivos, as chaves e o número do registro permitem rastrear o dado tipado até o original. Quando o valor do recebimento for exibido junto às alocações, calcule totais no grão de recebimento para evitar repetição do valor.

## Cenários e conferência

- No exemplo sintético de uma mesma parcela, um recebimento de R$ 400,00 em 08/04 vincula `PAG-001` (R$ 150,00 em 08/04) e `PAG-002` (R$ 250,00 em 10/04), ambos para `PAR-001`.
- No exemplo sintético de duas parcelas, um recebimento de R$ 800,00 em 10/05 vincula `PAG-008` (R$ 400,00 para `PAR-002` em 10/05) e `PAG-012` (R$ 400,00 para `PAR-003` em 10/06). As datas exercitam uma alocação posterior e são parte do fixture.
- A carga local deve conferir chaves, calendário, contrato e moeda entre recebimento, pagamento e parcela. Para este recorte, a data do recebimento precede ou coincide com os pagamentos associados, e a soma exata dos pagamentos coincide com o valor declarado de cada recebimento. O ensaio deve recusar referências ausentes, duplicidades, data incompatível e valor divergente.

Distribuição automática, recebimentos ainda sem alocação, estornos, saldos e indicadores dependem de requisitos próprios. A data e o vínculo vêm da fonte sintética deste lote.

## Etapas e acesso

A entrega usa [CSVs](../fixtures/credito_recebimento/), [DDL SQLite](../sql/local/013_credito_recebimento.sql) e [carregador](../scripts/credito_recebimento.py). O desenho reserva `raw.ingestao.credito_recebimento` para os dois originais e os nomes `recebimento` e `alocacao` em Bronze e Silver. Publicação no Databricks e suas permissões ficam para escopo autorizado. A consulta pode usar a Silver, com novas projeções Gold condicionadas a um consumo definido. [Arquitetura](../docs/architecture.md#responsabilidades-e-integração)

## Evidência da proposta

Em 22/12/2026, na base Git `1e467c4`, `.\.venv\Scripts\python.exe -B -` retornou 0 ao consultar o SQLite de crédito em leitura. Os 12 pagamentos encontraram parcela, contrato com a mesma moeda e calendário. A simulação dos dois agrupamentos e dos oito recebimentos individuais conciliou 10 recebimentos, 12 alocações e R$ 9.500,00 em ambos os grãos. A simulação verificou a viabilidade da proposta, com dados permanentes ainda sujeitos à aprovação do lote.

## Carga local

```powershell
.\.venv\Scripts\python.exe -B scripts/credito_recebimento.py
```

Em 22/12/2026, na base Git `9fccf65`, o comando retornou 0 na carga e no replay. Gerou `artifacts/credito_recebimento.sqlite3` com cinco tabelas, incluindo `silver_recebimento` e `silver_alocacao`. Os pagamentos de referência vêm de `artifacts/credito.sqlite3`, aberto em leitura. `--credito-db` e `--database` selecionam a referência e o destino.

`.\.venv\Scripts\python.exe -B -` retornou 0 em banco temporário. Conferiu os dois originais em RAW, R$ 9.500,00 em 10 recebimentos, os 12 vínculos e os dois casos com múltiplas alocações. Recusou nove entradas inválidas, incluindo diferença de um centavo, vínculo ausente, duplicidade, moeda e data incompatíveis. A reexecução reproduziu os bytes do banco e recusou um replay divergente. A base de crédito permaneceu idêntica byte a byte. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows. Evidência local do executor. O plano Databricks fica para uma etapa própria.

## Plano Databricks

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_credito_recebimento.py
```

Em 22/12/2026, na base Git `874badf`, o comando retornou 0 e gerou `artifacts/databricks_credito_recebimento_plan.json`. O SHA-256 do plano é `e6422a9163a16b7125415a01d75f44850725db98a2f56dd43533f27666a41cd1`. Ele prepara criação e carga parametrizada em cinco destinos Delta: `raw.ingestao.credito_recebimento` e as tabelas `recebimento` e `alocacao` em Bronze e Silver.

O [publicador](../scripts/databricks_credito_recebimento.py) exige os schemas existentes, o calendário até junho e conteúdo e metadados dos contratos, parcelas e pagamentos publicados. A chave de `alocacao` é `id_pagamento`. O plano concilia o conteúdo completo, insere quando a chave está ausente e faz o replay em leitura. `--execute` exige autorização específica, perfil, host, warehouse e o hash revisado.

`.\.venv\Scripts\python.exe -B -` retornou 0 com cliente simulado. Confirmou cinco criações, cinco cargas, retomada após a primeira criação e replay sem escritas. Pagamento divergente, parcela divergente, calendário incompleto, schema ausente ou conteúdo incompatível no destino bloquearam as escritas. O ensaio com hash incorreto retornou 1 antes da criação do cliente. A suíte `.\.venv\Scripts\python.exe -B scripts/verify.py` teve 118 testes aprovados e um skip de symlink no Windows. Evidência local e simulada do executor. A publicação depende da autorização e da disponibilidade do Databricks Free.

## Tentativas autorizadas de publicação

Em 22/12/2026 às 12h09 e em 23/12/2026 às 10h58 BRT, na base Git `080f42c`, `.\.venv\Scripts\python.exe -B -` conferiu o hash do plano e consultou os cinco destinos pelo Unity Catalog. Em ambas as tentativas, a partida do warehouse existente foi recusada com `Cannot create the resource, please try again later`. Os comandos retornaram 1 antes de submeter SQL. O warehouse permaneceu `STOPPED` e a releitura confirmou zero destinos nas duas tentativas. Os relatórios sanitizados estão em `artifacts/databricks_credito_recebimento_report.json` e `artifacts/databricks_credito_recebimento_retry_20261223.json`.

O erro não identifica a causa. O notebook serverless é uma opção documentada da Free Edition, com limites de computação da conta. A disponibilidade no workspace permanece sem prova. Um teste por esse caminho exige escopo próprio e deve começar em leitura, conferindo uma chamada SQL e o acesso às referências existentes. [Limites da Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) · [Notebook serverless](https://docs.databricks.com/aws/en/compute/serverless/notebooks)

## Leitura por notebook Serverless

Em 23/12/2026, na base Git `8ea8b04`, o responsável autorizou uma prova de leitura. Em um notebook de teste no workspace atual, a célula Python executou um único `spark.sql` com `SELECT 1` e contagens das quatro referências. O notebook indicava compute `Serverless`.

| Referência | Linhas |
| --- | ---: |
| `gold.auxiliar.dm_data` | 181 |
| `gold.credito.ft_contrato` | 6 |
| `gold.credito.ft_parcela` | 18 |
| `gold.credito.ft_pagamento` | 12 |

A célula exibiu `1` e as quatro contagens esperadas. A comparação com `artifacts/credito.sqlite3` em leitura coincidiu, e a API confirmou o warehouse SQL em `STOPPED` antes e depois. O teste criou apenas o notebook de prova, sem instruções de escrita em tabelas. A prova confirma a leitura via notebook com a identidade do responsável. A adaptação do publicador e a execução das cargas por esse caminho seguem em escopo próprio.

## Publicação por notebook Serverless

Em 23/12/2026, na base Git `4f65f6b`, o responsável autorizou publicar as cinco tabelas por notebook no workspace Free atual. O [gerador](../scripts/notebook_credito_recebimento.py) reutiliza o plano revisado e as verificações do publicador. O adaptador usa `spark.sql` com parâmetros e lê os metadados por SQL. [Parâmetros do Spark SQL](https://docs.databricks.com/aws/en/pyspark/reference/classes/sparksession/sql) · [Metadados das tabelas](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-aux-describe-table)

```powershell
.\.venv\Scripts\python.exe -B scripts/notebook_credito_recebimento.py --expected-plan-sha256 e6422a9163a16b7125415a01d75f44850725db98a2f56dd43533f27666a41cd1
```

O comando retornou 0 e gerou o fonte em `artifacts`. O ensaio local compilou o notebook e recusou um hash divergente. A conferência de metadados pelo CLI confirmou zero destinos antes da carga. O notebook Serverless registrou cinco criações, cinco cargas e uma segunda passagem somente leitura. Confira o resultado observado.

| Tabela publicada | Linhas |
| --- | ---: |
| `raw.ingestao.credito_recebimento` | 2 |
| `bronze.credito.recebimento` | 10 |
| `bronze.credito.alocacao` | 12 |
| `silver.credito.recebimento` | 10 |
| `silver.credito.alocacao` | 12 |

A segunda passagem comparou o conteúdo integral das cinco tabelas com o plano. Uma leitura independente pelo Unity Catalog confirmou os cinco objetos e seus metadados, e o SQL warehouse permaneceu `STOPPED`. A suíte local retornou 0, com 118 testes aprovados e um skip de symlink no Windows. A evidência cobre os recebimentos e as alocações. A originação permanece pendente.
