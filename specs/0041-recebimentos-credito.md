# DATA-037 — recebimentos e alocações de crédito

Proposta de 22/12/2026 para revisão. A [base de crédito](0034-base-credito.md) registra pagamentos por parcela. O lote proposto acrescenta a identificação do recebimento original e o vínculo com os pagamentos registrados. Isso permite consultar um único recebimento associado a mais de uma parcela ou a mais de um lançamento da mesma parcela.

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

Após aprovação, a primeira entrega prepara os CSVs em `fixtures/credito_recebimento/`, um DDL SQLite e um carregador local. A prova compara valores e referências, executa replay e confere a preservação do lote existente. O desenho reserva `raw.ingestao.credito_recebimento` para os dois originais e os nomes `recebimento` e `alocacao` em Bronze e Silver. Publicação no Databricks e suas permissões ficam para escopo autorizado. A consulta pode usar a Silver, com novas projeções Gold condicionadas a um consumo definido. [Arquitetura](../docs/architecture.md#responsabilidades-e-integração)

## Evidência da proposta

Em 22/12/2026, na base Git `1e467c4`, `.\.venv\Scripts\python.exe -B -` retornou 0 ao consultar o SQLite de crédito em leitura. Os 12 pagamentos encontraram parcela, contrato com a mesma moeda e calendário. A simulação dos dois agrupamentos e dos oito recebimentos individuais conciliou 10 recebimentos, 12 alocações e R$ 9.500,00 em ambos os grãos. A simulação verificou a viabilidade da proposta, com dados permanentes ainda sujeitos à aprovação do lote.
