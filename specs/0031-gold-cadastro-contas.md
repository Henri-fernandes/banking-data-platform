# DATA-027 — cadastro de contas na Gold

O próximo recorte disponibiliza contas, produtos associados e titularidade na Gold. As fontes são o [cadastro sintético de contas e titulares](0025-contas-databricks.md), o [cadastro sintético de produtos](0023-produtos-databricks.md) e a [publicação cadastral de clientes do lote B](0020-layer-domain-execution.md). A base de clientes incorpora a referência pública de UFs do IBGE. A entrega reaproveita essas fontes, sem ingestão adicional.

## Contrato proposto

| Objeto proposto | Grão e chave | Campos V1 |
| --- | --- | --- |
| `gold.contas.dm_conta` | Uma linha por conta. Chave `id_conta`. | `id_conta`, `cd_produto`, `nm_produto`, `cd_categoria`, `id_artefato`, `id_artefato_produto`. |
| `gold.contas.conta_titular` | Uma linha por vínculo. Chave `(id_conta, id_cliente)`. | `id_conta`, `id_cliente`, `id_publicacao_cliente`, `id_artefato`. |

Os dois objetos são propostos como views SQL no schema existente `gold.contas`. O lote tem três contas, dois produtos, quatro vínculos e três clientes distintos. A publicação de 31/03/2026 identifica a fonte usada para validar os titulares. A data serve à rastreabilidade do vínculo. O grão de cada objeto independe do calendário. A identidade e o acesso do aplicativo seguem no Friedman. Este recorte mantém o modelo de contas restrito ao cadastro e à titularidade.

- A dimensão enriquece `silver.cadastro.conta` com o produto de `silver.cadastro.produto` por `(cd_produto, id_artefato_produto)`, usando o `id_artefato` do lado do produto. O `id_artefato` exposto na dimensão identifica a conta de origem.
- A relação de titularidade deriva de `silver.cadastro.conta_titular`. Cada vínculo referencia uma conta por `id_conta` e um cliente validado em `silver.cadastro.cliente_uf` por `(id_publicacao_cliente, id_cliente)`, usando o `id_publicacao` do lado do cadastro. O `id_artefato` exposto identifica o vínculo de origem.
- A conta conjunta mantém uma linha na dimensão e uma linha por titular na relação. O cliente pode participar de mais de uma conta. A publicação deve conferir chaves únicas, campos obrigatórios e zero referências sem correspondência antes de criar as views.
- Cada leitura deriva das tabelas e da publicação referenciada na Silver. A V1 cobre o lote cadastral existente. Uma mudança na forma de versionar contas ou titularidade exige revisar o contrato das views.

## Critérios de aceite e execução

1. Preparar as projeções, as consultas de verificação e uma simulação local. Conferir a igualdade do conjunto de contas e vínculos com a origem, sem perdas ou multiplicação de linhas. Validar que `CTA-002` tem uma linha em `dm_conta` e os vínculos `DEMO-001` e `DEMO-003` em `conta_titular`.
2. Com autorização para OAuth e criação das duas views, usar o warehouse Databricks Free existente. Conferir as origens, a ausência dos destinos e o schema. Preservar os privilégios existentes e usar as permissões atuais do responsável. Permissões para outros consumidores requerem escopo próprio.
3. Executar e conferir as verificações antes e depois da criação. Uma reexecução deve confirmar as definições e o conteúdo já publicados, sem substituir objetos. Se apenas uma view existir, reconhecer sua identidade antes de continuar com a outra. Se o warehouse começou parado, encerrar em `STOPPED`.

## Evidência da proposta

Em 15/12/2026, na base Git `7820062`, `.\.venv\Scripts\python.exe -B -` abriu em modo de leitura os três bancos SQLite locais de contas, produtos e clientes. O ensaio em memória das junções retornou 0 e confirmou três contas, dois produtos, quatro vínculos, três clientes distintos, a publicação de 31/03/2026 e os dois titulares esperados de `CTA-002`. A verificação do executor cobre o lote local atual. As definições das views, a execução SQL no Databricks e as permissões ainda dependem da etapa de publicação.
