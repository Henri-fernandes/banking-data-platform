# DATA-027 — cadastro de contas na Gold

O próximo recorte disponibiliza contas, produtos associados e titularidade na Gold. As fontes são o [cadastro sintético de contas e titulares](0025-contas-databricks.md), o [cadastro sintético de produtos](0023-produtos-databricks.md) e a [publicação cadastral de clientes do lote B](0020-layer-domain-execution.md). A base de clientes incorpora a referência pública de UFs do IBGE. A entrega reaproveita essas fontes, sem ingestão adicional.

## Contrato V1

| View | Grão e chave | Campos V1 |
| --- | --- | --- |
| `gold.contas.dm_conta` | Uma linha por conta. Chave `id_conta`. | `id_conta`, `cd_produto`, `nm_produto`, `cd_categoria`, `id_artefato`, `id_artefato_produto`. |
| `gold.contas.conta_titular` | Uma linha por vínculo. Chave `(id_conta, id_cliente)`. | `id_conta`, `id_cliente`, `id_publicacao_cliente`, `id_artefato`. |

Os dois objetos são views SQL no schema existente `gold.contas`. O lote tem três contas, dois produtos, quatro vínculos e três clientes distintos. A publicação de 31/03/2026 identifica a fonte usada para validar os titulares. A data serve à rastreabilidade do vínculo. O grão de cada objeto independe do calendário. A identidade e o acesso do aplicativo seguem no Friedman. Este recorte mantém o modelo de contas restrito ao cadastro e à titularidade.

- A dimensão enriquece `silver.cadastro.conta` com o produto de `silver.cadastro.produto` por `(cd_produto, id_artefato_produto)`, usando o `id_artefato` do lado do produto. O `id_artefato` exposto na dimensão identifica a conta de origem.
- A relação de titularidade deriva de `silver.cadastro.conta_titular`. Cada vínculo referencia uma conta por `id_conta` e um cliente validado em `silver.cadastro.cliente_uf` por `(id_publicacao_cliente, id_cliente)`, usando o `id_publicacao` do lado do cadastro. O `id_artefato` exposto identifica o vínculo de origem.
- A conta conjunta mantém uma linha na dimensão e uma linha por titular na relação. O cliente pode participar de mais de uma conta. A publicação deve conferir chaves únicas, campos obrigatórios e zero referências sem correspondência antes de criar as views.
- Cada leitura deriva das tabelas e da publicação referenciada na Silver. A V1 cobre o lote cadastral existente. Uma mudança na forma de versionar contas ou titularidade exige revisar o contrato das views.

## Critérios de aceite e execução

1. Preparar as projeções, as consultas de verificação e uma simulação local. Conferir a igualdade do conjunto de contas e vínculos com a origem, sem perdas ou multiplicação de linhas. Validar que `CTA-002` tem uma linha em `dm_conta` e os vínculos `DEMO-001` e `DEMO-003` em `conta_titular`.
2. Com autorização para OAuth e criação das duas views, usar o warehouse Databricks Free existente. Conferir as origens, a ausência dos destinos e o schema. Preservar os privilégios existentes e usar as permissões atuais do responsável. Permissões para outros consumidores requerem escopo próprio.
3. Executar e conferir as verificações antes e depois da criação. Uma reexecução deve confirmar as definições e o conteúdo já publicados, sem substituir objetos. Se apenas uma view existir, reconhecer sua identidade antes de continuar com a outra. Se o warehouse começou parado, encerrar em `STOPPED`.

## Evidência da proposta

Em 15/12/2026, na base Git `7820062`, `.\.venv\Scripts\python.exe -B -` abriu em modo de leitura os três bancos SQLite locais de contas, produtos e clientes. O ensaio em memória das junções retornou 0 e confirmou três contas, dois produtos, quatro vínculos, três clientes distintos, a publicação de 31/03/2026 e os dois titulares esperados de `CTA-002`.

## Publicação no Databricks Free

O responsável aprovou o desenho, o uso do OAuth e o warehouse existentes para criar e validar as duas views. A execução partiu da base Git `9b4811a` com o [DDL 011](../sql/databricks/011_gold_contas.sql) e a [validação de origem 012](../sql/databricks/012_gold_contas_validacao.sql). O ensaio local executou as projeções do DDL e as junções da validação sobre SQLite em memória. O comparador reconciliou todos os campos com as referências abertas em leitura. O comando `.\.venv\Scripts\python.exe -B artifacts/data027_execute.py` retornou 0.

O mesmo comando com `--cli <CLI existente>` retornou 0. Com ambos os destinos inicialmente ausentes, conferiu as origens e criou apenas as views. Tipo, proprietário, comentário, assinatura e definição corresponderam ao DDL. As leituras retornaram as mesmas três contas e quatro titularidades do lote local, inclusive `CTA-002` com dois titulares. O warehouse começou e voltou a `STOPPED`. O relatório da execução e os hashes dos SQLs ficaram em `artifacts/data027-execution.json`, ignorado pelo Git. Autoavaliação do executor. O teste usa a identidade autorizada e as permissões vigentes.

A segunda execução, com `--read-only --report artifacts/data027-readback.json`, retornou 0. Encontrou as duas views existentes, confirmou as definições e os mesmos resultados e encerrou em `STOPPED`. O próximo recorte cadastral pode partir das chaves `id_cliente` e `cd_produto` já verificadas.
