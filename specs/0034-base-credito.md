# DATA-030 — lote integrado de crédito

O responsável pediu que as próximas tabelas sejam entregues em conjunto. O primeiro lote de crédito reúne modalidade, contrato, parcela e pagamento, com uma validação local e uma janela de publicação no Databricks Free para o lote inteiro. O esquema segue a [decisão de nomes e domínios](../docs/decisions/0001-layer-catalog-naming.md). As relações de cliente e data reaproveitam as [dimensões cadastrais](0032-gold-cliente-produto.md) e o [calendário](0023-produtos-databricks.md).

## Fonte, período e volume propostos

Quatro CSVs sintéticos e versionados. O lote inclui seis clientes PF/PJ da publicação cadastral de 31/03/2026, seis contratos com contratação em março e parcelas com vencimentos e pagamentos entre abril e junho de 2026. Os vencimentos e valores são informados nos CSVs. Os valores nominais usam BRL e precisão decimal `DECIMAL(18,2)`. A referência pública do IBGE continua na dimensão de clientes.

| View Gold | Grão e chave | Volume e principais campos de origem |
| --- | --- | --- |
| `gold.credito.dm_modalidade` | Uma linha por modalidade, chave `cd_modalidade`. | 2 modalidades sintéticas. Código e nome. |
| `gold.credito.ft_contrato` | Uma linha por contrato de origem, chave `id_contrato`. | 6 contratos. Cliente e publicação cadastral, modalidade, data, valor contratado e moeda. |
| `gold.credito.ft_parcela` | Uma linha por parcela prevista, chave `id_parcela`. | 18 parcelas. Contrato, número da parcela, vencimento e valor nominal. O par `(id_contrato, nr_parcela)` é único. |
| `gold.credito.ft_pagamento` | Uma linha por pagamento informado, chave `id_pagamento`. | 12 eventos. Parcela, data e valor pago informado na origem. |

Cada contrato referencia uma modalidade e um cliente por `(id_cliente, id_publicacao_cliente)`. Cada parcela referencia um contrato. Um pagamento referencia uma parcela, que pode ter zero, um ou vários pagamentos. O fixture deve conter pelo menos uma parcela com dois pagamentos e outra sem pagamento. A moeda é identificada no contrato e conferida com a dos registros dependentes quando prevista no CSV. A expansão proposta de `gold.auxiliar.dm_data` acrescenta as 91 datas de abril a junho, totalizando 181 dias, com as 90 datas atuais preservadas. Datas de contratação, vencimento e pagamento são atributos dos eventos.

## Objetos e critérios de publicação

- `raw.ingestao.credito` guarda quatro arquivos originais com hash e bytes. `bronze.credito` e `silver.credito` recebem uma tabela para cada entidade, com nomes `modalidade`, `contrato`, `parcela` e `pagamento`. `gold.credito` recebe as quatro views. São nove tabelas novas e quatro views. O calendário existente recebe somente as datas novas.
- A Bronze preserva os valores recebidos. A Silver valida tipos, campos obrigatórios, chaves únicas, datas no calendário, moedas previstas e referências sem órfãos. A Gold projeta os grãos aprovados sem multiplicar linhas ao atravessar relações de um para muitos. Cada linha mantém a origem por artefato e número de registro.
- A carga local deve ser atômica e reconciliar as quatro fontes e todos os destinos. Referência inválida, linha duplicada ou formato inválido devem impedir a publicação. O replay deve manter os mesmos dados. Na Free, conferir metadados e referências antes das escritas, reconciliar as tabelas e publicar as views após validar o lote. Uma releitura final confirma a integridade dos quatro conjuntos. Retomadas devem partir dos destinos já reconciliados.
- A publicação usa OAuth e warehouse Free existentes com os privilégios atuais. Caso ausentes, o escopo proposto inclui os schemas `bronze.credito`, `silver.credito` e `gold.credito`. Inclui também inserir as 91 datas em `gold.auxiliar.dm_data` e publicar os 13 objetos listados. Caso o warehouse comece parado, confirmar `STOPPED` ao final.

As bases guardam os valores de origem. Regras de saldo devedor, juros, amortização, liquidação, atraso, provisão e indicadores aguardam requisitos de negócio versionados. Autenticação e consumo no aplicativo seguem no Friedman.

## Evidência da proposta

Em 15/12/2026, na base Git `11f68c9`, `.\.venv\Scripts\python.exe -B -` leu em SQLite as referências de clientes e calendário e retornou 0. Confirmou seis clientes distintos `DEMO-001` a `DEMO-006`, com PF e PJ na mesma publicação, as 90 datas existentes e as 91 datas adicionais sem sobreposição. A conferência cobre as dependências locais do desenho. A criação dos CSVs, a carga local e a publicação remota seguem para a entrega do lote após aprovação.

## Carga local verificada

Em 17/12/2026, na base Git `b46901d`, o lote foi implementado com quatro CSVs sintéticos em `fixtures/credito`. O [carregador](../scripts/credito.py) usa o [DDL SQLite](../sql/local/007_credito.sql) e abre as referências de clientes e calendário em leitura. Na raiz do projeto, com `artifacts/customer_geography_scale_pilot.sqlite3` e `artifacts/produtos_calendario.sqlite3` preparados, execute `.\.venv\Scripts\python.exe -B scripts/credito.py`. O destino padrão é `artifacts/credito.sqlite3`. A carga preserva texto literal em Bronze, decimal exato com duas casas em Silver, a origem de cada linha e a publicação de clientes na tabela de contratos. O calendário estendido é gravado no banco de crédito.

A carga e o replay retornaram 0. A conferência em bancos temporários com `.\.venv\Scripts\python.exe -B -` retornou 0 e comprovou quatro originais idênticos aos CSVs, 181 datas, 2 modalidades, 6 contratos, 18 parcelas e 12 pagamentos. `PAR-001` tem dois pagamentos informados. Sete parcelas ficaram sem evento de pagamento no fixture. As três relações internas foram validadas por chaves estrangeiras. A publicação fixa e o cadastro de clientes foram conferidos em modo somente leitura.

Nove entradas inválidas foram recusadas, cobrindo ID duplicado, número de parcela repetido no contrato, pagamento ou parcela sem referência, cliente ou modalidade ausente, moeda, data e escala decimal. As recusas preservaram a carga existente e deixaram os destinos novos sem objetos publicados. O replay preservou o arquivo de destino byte a byte e as duas referências conservaram os hashes. Autoavaliação do executor.

`.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0, com 118 testes aprovados e um skip por falta de privilégio para symlink no Windows.

## Publicação em lote no Databricks Free

O [publicador](../scripts/databricks_credito.py) gera o DDL e os `MERGE` parametrizados a partir do CSV, do contrato local e dos dados reconciliados em SQLite. O modo padrão gera `artifacts/databricks_credito_plan.json` em disco, com as assinaturas dos calendários de 90 e 181 dias e o conteúdo esperado dos 13 objetos. O modo `--execute` utiliza o perfil, host e warehouse autorizados e exige `--expected-plan-sha256` igual ao plano local revisado. O relatório local fica em `artifacts/databricks_credito_report.json`.

Na base Git `05e5781`, duas preparações retornaram 0 e geraram o mesmo SHA-256 `f6b57013fac9ccaff648afd81f4ea1fbcb33f0860df10c154931d33830d13bf4`. A simulação com cliente em memória conferiu as 26 escritas previstas para um lote inicial, recusou uma releitura com destinos ausentes e confirmou zero escritas na releitura do lote completo. A revisão do plano conferiu os destinos, os parâmetros dos nove `MERGE` de crédito e a extensão sem sobreposição no calendário.

Em 17/12/2026, após autorização para o lote completo, a primeira consulta de warehouse encontrou a sessão OAuth inválida e parou antes das escritas. O perfil foi autenticado novamente e `.\.venv\Scripts\python.exe -B scripts/databricks_credito.py --execute`, com os parâmetros autorizados e o hash revisado, retornou 0. Na mesma sessão, o publicador criou os três schemas e os 13 objetos, carregou as nove tabelas e inseriu 91 datas em `gold.auxiliar.dm_data`. A leitura conferiu as 181 datas campo a campo, inclusive as 90 datas já publicadas, e os seis clientes da publicação de março.

| View publicada | Linhas reconciliadas |
| --- | ---: |
| `gold.credito.dm_modalidade` | 2 |
| `gold.credito.ft_contrato` | 6 |
| `gold.credito.ft_parcela` | 18 |
| `gold.credito.ft_pagamento` | 12 |

O relatório registrou 57 declarações, com 26 operações de escrita. A releitura das nove tabelas e quatro views foi somente leitura e confirmou todos os campos, inclusive os bytes dos quatro CSVs em RAW. O warehouse começou e terminou em `STOPPED`. Autoavaliação do executor. Regras financeiras e contratos para consumo permanecem em escopo próprio.
