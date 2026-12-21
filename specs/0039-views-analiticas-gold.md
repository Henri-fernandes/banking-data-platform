# DATA-035 — decisão sobre as consultas da Gold

As quatro consultas ficam no [kit SQL](../sql/databricks/016_gold_consultas.sql), já conferido no Databricks Free. Os objetos abaixo foram avaliados na proposta inicial e sua criação foi retirada do escopo. O [catálogo da Gold](../docs/catalogo-gold.md) registra as bases publicadas e seus grãos.

| Nome avaliado | Grão e chave | Conteúdo disponível no kit | Linhas verificadas |
| --- | --- | --- | ---: |
| `gold.contas.vw_conta` | Uma linha por `id_conta`. | Produto, quantidade de vínculos de titularidade e quantidade de movimentos. | 3 |
| `gold.credito.vw_contrato` | Uma linha por `id_contrato`. | Cliente, tipo cadastral, modalidade e contagens de parcelas, pagamentos, garantias, renegociações e cobranças. | 6 |
| `gold.mercado.vw_observacao` | Uma linha por `(dt_referencia, cd_serie)`. | Observações de câmbio e juros com série e unidade de origem. | 547 |
| `gold.mercado.vw_posicao` | Uma linha por `(dt_posicao, id_carteira, id_instrumento)`. | Posição informada, nomes de carteira e instrumento, moeda e cotações públicas de compra e venda em colunas separadas. | 10 |

## Critério para uma view adicional

Registrar o consumidor, a consulta recorrente ou o limite de acesso que a view precisa oferecer. Definir grão, colunas, permissões e comportamento esperado antes da publicação. Consultas de conferência e exploração podem permanecer no kit enquanto atendem ao uso atual. Os requisitos do aplicativo continuam no Friedman.

## Revisão do inventário existente

A Gold tem uma tabela Delta de calendário e 20 views. A leitura do DDL e dos planos locais classificou 16 como projeções diretas da Silver. As outras quatro contêm junção ou filtro: `gold.contas.dm_conta`, `gold.cadastro.dm_cliente`, `gold.mercado.ft_cambio` e `gold.mercado.ft_juros`. As 16 projeções são candidatas à revisão de consumo. Sua necessidade depende dos caminhos usados por consultas, aplicações e contratos de acesso.

## Evidência da proposta

Em 17/12/2026, `.\.venv\Scripts\python.exe -B artifacts/data034_execute.py` reproduziu as quatro contagens do kit na base Git `d82ba9b`. A [execução remota anterior](0038-catalogo-gold.md) conferiu o conteúdo integral dessas consultas. Na base `68675da`, `.\.venv\Scripts\python.exe -B -` recompôs as definições dos 20 objetos a partir dos SQLs e dos planos de publicação, com retorno 0. Essa conferência cobre os objetos versionados. O uso efetivo por consumidores ainda requer levantamento próprio.

## Dependências encontradas no repositório

Em 21/12/2026, na base `fdbf7cd`, a busca com `rg` e a comparação dos nomes com `.\.venv\Scripts\python.exe -B -` retornaram 0. O kit referencia 17 das 20 views. Dentre as três restantes, `gold.cadastro.dm_produto` aparece na [validação cadastral](../sql/databricks/014_gold_cadastro_validacao.sql). `gold.credito.dm_tipo_garantia` e `gold.mercado.ft_operacao` aparecem nos artefatos de publicação, mas ficaram fora do kit e das validações de outros lotes. São as duas primeiras candidatas a examinar no workspace. O trecho local disponível do Friedman foi pesquisado em arquivos de código e configuração por referências literais aos namespaces Gold e ao Databricks. A busca retornou zero arquivos correspondentes. A conferência cobre o código consultado e deixa em aberto consumidores configurados fora dos repositórios ou com nomes construídos dinamicamente.

O [SQL de dependências](../sql/databricks/017_gold_dependencias.sql) prepara duas leituras. A primeira conta menções aos nomes qualificados e indica quantas definições estão legíveis. Uma menção é um indício textual. A segunda resume registros de linhagem dos últimos 30 dias por view, incluindo possíveis execuções de validação. O Databricks limita a visibilidade das definições e a cobertura dos eventos de linhagem. Uma contagem zero precisa ser interpretada com esses limites e com o inventário de consumidores. [Metadados de views](https://docs.databricks.com/aws/en/sql/language-manual/information-schema/views) · [Linhagem do Databricks](https://docs.databricks.com/aws/en/admin/system-tables/lineage)

As duas consultas foram simuladas em SQLite com dados de exemplo e funções equivalentes. `.\.venv\Scripts\python.exe -B -` retornou 0 e confirmou a procura por nome qualificado, a contagem de definições disponíveis e a janela de datas.

## Conferência no workspace

Em 21/12/2026, na base `dd8cfa2`, o responsável autorizou o acesso ao OAuth e ao warehouse Free para conferência em leitura. O executor local `.\.venv\Scripts\python.exe -B artifacts/data035_dependencies.py --execute` recebeu uma recusa do warehouse antes de obter ID de declaração e retornou 1. O estado inicial e o final foram `STOPPED`. Essa tentativa deixou `system.access.table_lineage` sem resultado.

O executor `.\.venv\Scripts\python.exe -B artifacts/data035_metadata.py`, com os argumentos locais autorizados, usou apenas GET nas APIs do Unity Catalog e de histórico SQL e retornou 0. Confirmou as 20 views do projeto entre 24 views visíveis em `workspace`, `raw`, `bronze`, `silver` e `gold`. As 24 tinham definição legível e lista de dependências disponível. Nessas definições e listas, a busca apontou zero referências às 20 views Gold. O histórico visível de 30 dias trouxe 1.279 registros com SQL disponível. Foram conservadas apenas as contagens e a cobertura em `artifacts/data035-metadata.json`, ignorado pelo Git. [Unity Catalog API](https://docs.databricks.com/api/workspace/tables/list) · [API de histórico SQL](https://docs.databricks.com/api/workspace/queryhistory/list)

| View candidata | Referências nas definições e listas | Menções em SQL concluído | Menções que coincidem com o SQL do publicador |
| --- | ---: | ---: | ---: |
| `gold.credito.dm_tipo_garantia` | 0 | 3 | 3 |
| `gold.mercado.ft_operacao` | 0 | 3 | 3 |

Cada conjunto de três menções coincide com a criação da view e com duas leituras de conferência do lote. Nenhuma dessas menções trouxe metadados de painel, job, notebook ou consulta salva no histórico retornado. A revisão cobre definições visíveis e menções literais na janela consultada. Referências dinâmicas, consultas antigas e acessos fora desse histórico continuam em aberto.

As duas candidatas podem entrar em uma única entrega de simplificação após autorização para retirada. O escopo proposto inclui ajustar os planos de publicação que hoje recriam as duas views, atualizar o catálogo da Gold, confirmar os caminhos Silver `silver.credito.tipo_garantia` e `silver.mercado.operacao` e conferir o kit SQL depois da retirada.
