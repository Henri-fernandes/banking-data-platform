# DATA-031 — garantias, renegociações e cobrança

A publicação inicial está registrada abaixo. Os tipos de garantia seguem disponíveis em `silver.credito.tipo_garantia` após a [simplificação da Gold](0039-views-analiticas-gold.md#retirada-aprovada).

O próximo lote amplia a [base de crédito publicada](0034-base-credito.md) com quatro novas bases. O recorte registra dados de origem ligados aos contratos e às parcelas já existentes. A proposta mantém os nomes curtos e os grãos por registro ou evento.

| View Gold proposta | Grão e chave | Volume e campos de origem |
| --- | --- | --- |
| `gold.credito.dm_tipo_garantia` | Um tipo por `cd_tipo_garantia`. | 3 tipos sintéticos, com código e nome. |
| `gold.credito.ft_garantia` | Uma garantia cadastrada por `id_garantia`. | 6 garantias, com contrato, tipo, data de registro e valor declarado em BRL. |
| `gold.credito.ft_renegociacao` | Um evento por `id_renegociacao`. | 4 eventos, com contrato de origem, data e resultado informado pela fonte. |
| `gold.credito.ft_cobranca` | Uma ação registrada por `id_cobranca`. | 12 ações, com parcela, data, canal e resultado informado pela fonte. |

## Dados e relacionamentos

Quatro CSVs sintéticos e versionados fornecem os registros de abril a junho de 2026. A dimensão de tipos referencia apenas os rótulos do fixture. Cada garantia aponta para um contrato e um tipo. Cada renegociação aponta para o contrato original. Cada ação de cobrança aponta para uma parcela, que pode ter várias ações. A carga verifica as relações com `ft_contrato`, `ft_parcela` e `gold.auxiliar.dm_data`. O cadastro de clientes e a referência pública de UFs continuam acessíveis pelo contrato.

O fixture inclui um contrato com duas garantias, outro sem garantia, duas renegociações registradas para o mesmo contrato e duas ações para a mesma parcela na mesma data. Essas combinações validam a cardinalidade e as chaves dos novos objetos. Valor declarado, canal e resultado são atributos informados no arquivo. Alteração de condições contratuais, cálculo de atraso, elegibilidade, saldo, provisão e eficácia de cobrança dependem de requisitos de negócio versionados.

## Publicação proposta

- `raw.ingestao.credito_evento` guarda os quatro novos originais com bytes e hash em um objeto próprio. Assim, a leitura exata dos quatro artefatos do primeiro lote continua válida. `bronze.credito` e `silver.credito` recebem `tipo_garantia`, `garantia`, `renegociacao` e `cobranca`. A Gold recebe as quatro views descritas acima. São nove tabelas e quatro views novas nos schemas já existentes.
- Bronze preserva os atributos do CSV. Silver confere chaves, campos obrigatórios, datas, decimal exato `DECIMAL(18,2)` para os valores declarados, moeda BRL e referências ao primeiro lote. A Gold projeta os grãos com `id_artefato` e `nr_registro`. Uma relação sem correspondência ou um identificador duplicado bloqueia a carga local.
- A implementação local deve reconciliar todos os objetos e provar retorno seguro após erro e replay do lote completo. Na publicação, conferir referências em leitura, validar os 13 objetos novos, verificar que os registros existentes não receberam escritas e confirmar `STOPPED` se o warehouse começou parado. O calendário até junho já cobre o lote.
- O escopo operacional proposto usa o OAuth e o warehouse Databricks Free existentes, com os privilégios vigentes. A autorização cobre a criação e carga dos 13 objetos novos. Grants e integração com o Friedman seguem em escopo próprio.

## Evidência da proposta

Em 17/12/2026, na base Git `5d814ee`, `.\.venv\Scripts\python.exe -B -` abriu `artifacts/credito.sqlite3` em leitura e retornou 0. Confirmou seis contratos, 18 parcelas vinculadas e as 91 datas entre abril e junho. A conferência do executor cobre as dependências locais. A próxima ação após a aprovação é implementar, validar e publicar as quatro bases como um único lote.

## Implementação local

Na base Git `c118cfa`, os quatro CSVs em `fixtures/credito_eventos` foram carregados no SQLite com o [carregador](../scripts/credito_eventos.py) e o [DDL](../sql/local/008_credito_eventos.sql). O comando `.\.venv\Scripts\python.exe -B scripts/credito_eventos.py`, com `artifacts/credito.sqlite3` já preparado, retornou 0 na carga e no replay. O destino padrão é `artifacts/credito_eventos.sqlite3`. Bronze mantém o texto original. Silver e Gold representam os valores declarados em texto decimal de duas casas no SQLite para preservar a precisão.

A conferência em bancos temporários com `.\.venv\Scripts\python.exe -B -` retornou 0. Confirmou duas garantias e duas renegociações em `CTR-001`, duas ações em `PAR-002` em 11/05/2026 e a integridade referencial. Seis casos inválidos foram recusados, cobrindo tipo, contrato ou parcela ausente, ID duplicado, data fora do recorte e escala decimal. O banco publicado permaneceu byte a byte igual após as recusas e o replay. Novos destinos de entradas inválidas ficaram sem objetos publicados. A referência local de crédito preservou seus bytes. A suíte `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0, com 118 testes aprovados e um skip de symlink por privilégio local do Windows.

## Preparação do Databricks Free

O [publicador](../scripts/databricks_credito_eventos.py) reutiliza a geração de DDL, os `MERGE` parametrizados e a reconciliação do primeiro lote. A preparação local `.\.venv\Scripts\python.exe -B scripts/databricks_credito_eventos.py` retornou 0, com o plano `cdf49108f02ddffd40f517b2b98aa0f1d375da74fbe38995b0d8e28f3706bfbc`. A conferência do plano confirmou 13 destinos novos, nove `MERGE` e quatro views. Os schemas, o calendário, os contratos e as parcelas são requisitos verificados somente em leitura. A nova preparação do primeiro lote produziu o mesmo hash já comprovado na DATA-030.

## Execução no Databricks Free

Em 17/12/2026, o responsável autorizou a implementação e a publicação do lote completo. `.\.venv\Scripts\python.exe -B scripts/databricks_credito_eventos.py --execute`, com o perfil, host e warehouse autorizados e o hash revisado, retornou 0. O publicador conferiu as 181 datas, os seis contratos e as 18 parcelas existentes em leitura e publicou os novos objetos nos schemas já disponíveis.

| View publicada | Linhas reconciliadas |
| --- | ---: |
| `gold.credito.dm_tipo_garantia` | 3 |
| `gold.credito.ft_garantia` | 6 |
| `gold.credito.ft_renegociacao` | 4 |
| `gold.credito.ft_cobranca` | 12 |

O relatório em `artifacts/databricks_credito_eventos_report.json`, ignorado pelo Git, registrou 54 declarações, com 22 escritas limitadas aos 13 objetos novos. A releitura foi somente leitura e confirmou todos os campos do lote, os quatro CSVs em RAW e as referências ao primeiro lote. O warehouse começou e voltou a `STOPPED`. Autoavaliação do executor. O lote está disponível para consumo após definição do contrato de acesso aplicável.
