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
