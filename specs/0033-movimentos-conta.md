# DATA-029 — base de movimentos de conta

O cadastro já relaciona [contas e titulares](0031-gold-cadastro-contas.md), [clientes e produtos](0032-gold-cliente-produto.md) e [calendário](0023-produtos-databricks.md). A próxima proposta adiciona a primeira fonte de eventos do domínio de contas. O objetivo é disponibilizar uma base de movimentos individuais para consumo posterior. A definição de indicadores e o consumo no aplicativo seguem no Friedman.

## Fonte, período e volume propostos

Um CSV sintético e versionado, com 12 movimentos em 25, 27, 30 e 31 de março de 2026 para as contas `CTA-001`, `CTA-002` e `CTA-003`. O lote deve incluir dois movimentos na mesma conta e data. O CSV é a fonte dos identificadores, datas e valores nominais do ensaio. A moeda proposta é BRL. As dimensões já publicadas fornecem as referências de conta e data. A base pública de UFs permanece ligada ao cadastro do cliente.

| Objeto proposto | Tipo, grão e chave |
| --- | --- |
| `raw.ingestao.movimento` | Tabela. Um arquivo original por `id_artefato`, com bytes, hash e identificação da fonte. |
| `bronze.contas.movimento` | Tabela. Uma linha de origem por `(id_artefato, nr_registro)`, com os valores do CSV. |
| `silver.contas.movimento` | Tabela. Uma linha por `id_movimento`, com os campos tipados e a origem da linha. |
| `gold.contas.ft_movimento` | View. Uma linha por `id_movimento`, projetada da Silver, com chaves para conta e data. |

## Contrato técnico proposto

Campos V1 de Silver e Gold: `id_movimento`, `id_conta`, `dt_movimento`, `vl_movimento`, `cd_moeda`, `id_artefato` e `nr_registro`. O valor é o decimal do arquivo, com precisão de 18 dígitos e duas casas propostas para o ensaio. A data registra o dia informado pela fonte. Significado do sinal, crédito e débito, datas contábeis, estornos, regras de saldo e indicadores aguardam requisitos versionados do responsável. A V1 preserva os campos recebidos e a linhagem através das camadas.

- `id_conta` referencia o cadastro de contas e `dt_movimento` referencia `gold.auxiliar.dm_data.dt_data`. A titularidade continua disponível pela ponte conta–cliente. A conta conjunta pode ter vários titulares, enquanto cada movimento pertence a uma única conta.
- A validação deve conferir os campos obrigatórios, o formato de data e decimal, o código de moeda do lote e a unicidade de `id_movimento`. Conta, data ou moeda fora do recorte devem impedir a publicação do lote. A comparação deve conferir as 12 linhas, seus campos e a linhagem até os bytes do CSV.
- A primeira entrega de implementação é local, em SQLite, com valores decimais preservados sem arredondamento. O replay do mesmo arquivo deve manter as 12 linhas e a mesma evidência de origem. Duas linhas com a mesma conta e data e IDs diferentes devem aparecer como dois movimentos. Um ID duplicado e um movimento com referência inexistente devem ser recusados sem alterar a saída anterior.
- A publicação no Databricks Free requer autorização específica para OAuth, warehouse, eventuais schemas `bronze.contas` e `silver.contas` e os quatro objetos propostos. O recorte usa os privilégios vigentes. Consumo por outras identidades, regras financeiras e datas de posição exigem requisitos próprios.

## Evidência da proposta

Em 15/12/2026, na base Git `74af7ff`, `.\.venv\Scripts\python.exe -B -` leu os CSVs existentes e abriu o calendário SQLite em leitura. Retornou 0 e confirmou as três contas, os dois titulares de `CTA-002` e a presença das quatro datas propostas no calendário. A conferência do executor cobre as referências para o lote. A próxima ação, após aprovação do recorte, é preparar o CSV sintético, o contrato e a carga local.
