# Dicionário de colunas da Gold

Os tipos e a ordem das colunas seguem o SQL versionado para o Databricks. O [catálogo da Gold](catalogo-gold.md) reúne grãos, chaves lógicas, volumes e evidências por lote. As duas bases Silver no fim da página complementam as consultas de crédito e tesouraria.

## Calendário

### `gold.auxiliar.dm_data`

Calendário compartilhado.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `dt_data` | `DATE` | Data civil. |
| `nr_ano` | `INT` | Ano civil da data. |
| `nr_mes` | `INT` | Mês do ano, de 1 a 12. |
| `nr_dia` | `INT` | Dia do mês. |
| `fl_fim_mes` | `INT` | Indicador de último dia do mês (1 para sim, 0 para não). |

## Cadastro

### `gold.cadastro.dm_cliente`

Origem direta na Silver `silver.cadastro.cliente_uf`.

Recorte da publicação de 31/03/2026. A data de referência descreve a publicação cadastral.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_cliente` | `STRING` | Identificador do cliente sintético. |
| `tp_cliente` | `STRING` | Tipo cadastral (PF ou PJ). |
| `cd_uf` | `BIGINT` | Código da unidade federativa no IBGE. |
| `sg_uf` | `STRING` | Sigla da unidade federativa. |
| `nm_uf` | `STRING` | Nome da unidade federativa. |
| `cd_regiao` | `BIGINT` | Código da região no IBGE. |
| `nm_regiao` | `STRING` | Nome da região. |
| `id_publicacao` | `STRING` | Identificador da publicação cadastral. |
| `dt_referencia` | `DATE` | Data de referência do registro. |
| `nr_revisao` | `BIGINT` | Número da revisão da publicação cadastral. |
| `id_artefato_cliente` | `STRING` | Identificador do artefato de cadastro sintético. |
| `id_artefato_uf` | `STRING` | Identificador do artefato de referência do IBGE. |

### `gold.cadastro.dm_produto`

Origem direta na Silver `silver.cadastro.produto`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_produto` | `STRING` | Código do produto. |
| `nm_produto` | `STRING` | Nome do produto. |
| `cd_categoria` | `STRING` | Categoria do produto. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |

## Contas

### `gold.contas.dm_conta`

Origem direta na Silver `silver.cadastro.conta` e `silver.cadastro.produto`.

A junção usa `cd_produto` e `id_artefato_produto`. Sem correspondência, `nm_produto` e `cd_categoria` podem ser nulos.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_conta` | `STRING` | Identificador da conta. |
| `cd_produto` | `STRING` | Código do produto. |
| `nm_produto` | `STRING` | Nome do produto. |
| `cd_categoria` | `STRING` | Categoria do produto. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `id_artefato_produto` | `STRING` | Identificador do artefato da versão do produto vinculada à conta. |

### `gold.contas.conta_titular`

Origem direta na Silver `silver.cadastro.conta_titular`.

Para identificar o cliente da mesma publicação, junte `(id_cliente, id_publicacao_cliente)` a `(id_cliente, id_publicacao)` em `gold.cadastro.dm_cliente`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_conta` | `STRING` | Identificador da conta. |
| `id_cliente` | `STRING` | Identificador do cliente sintético. |
| `id_publicacao_cliente` | `STRING` | Identificador da publicação cadastral vinculada ao cliente. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |

### `gold.contas.ft_movimento`

Origem direta na Silver `silver.contas.movimento`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_movimento` | `STRING` | Identificador do movimento. |
| `id_conta` | `STRING` | Identificador da conta. |
| `dt_movimento` | `DATE` | Dia do movimento informado pela origem. |
| `vl_movimento` | `DECIMAL(18,2)` | Valor informado, com o sinal da origem, na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

## Crédito

### `gold.credito.dm_modalidade`

Origem direta na Silver `silver.credito.modalidade`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_modalidade` | `STRING` | Código da modalidade de crédito. |
| `nm_modalidade` | `STRING` | Nome da modalidade de crédito. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_contrato`

Origem direta na Silver `silver.credito.contrato`.

Use `cd_modalidade` para a dimensão de modalidade e o par `(id_cliente, id_publicacao_cliente)` para a dimensão de cliente.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_contrato` | `STRING` | Identificador do contrato. |
| `id_cliente` | `STRING` | Identificador do cliente sintético. |
| `cd_modalidade` | `STRING` | Código da modalidade de crédito. |
| `dt_contrato` | `DATE` | Data de contratação informada. |
| `vl_contratado` | `DECIMAL(18,2)` | Valor nominal contratado na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_publicacao_cliente` | `STRING` | Identificador da publicação cadastral vinculada ao cliente. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_parcela`

Origem direta na Silver `silver.credito.parcela`.

Além da chave `id_parcela`, o par `(id_contrato, nr_parcela)` é único no lote.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_parcela` | `STRING` | Identificador da parcela. |
| `id_contrato` | `STRING` | Identificador do contrato. |
| `nr_parcela` | `BIGINT` | Número da parcela no contrato. |
| `dt_vencimento` | `DATE` | Data de vencimento prevista. |
| `vl_parcela` | `DECIMAL(18,2)` | Valor nominal previsto para a parcela na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_pagamento`

Origem direta na Silver `silver.credito.pagamento`.

O vínculo com o contrato passa por `ft_parcela`. Uma parcela pode receber vários pagamentos.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_pagamento` | `STRING` | Identificador do evento de pagamento. |
| `id_parcela` | `STRING` | Identificador da parcela. |
| `dt_pagamento` | `DATE` | Data do pagamento informado. |
| `vl_pago` | `DECIMAL(18,2)` | Valor do pagamento na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_garantia`

Origem direta na Silver `silver.credito.garantia`.

O tipo está em [`silver.credito.tipo_garantia`](#silvercreditotipo_garantia).

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_garantia` | `STRING` | Identificador da garantia registrada. |
| `id_contrato` | `STRING` | Identificador do contrato. |
| `cd_tipo_garantia` | `STRING` | Código do tipo de garantia. |
| `dt_registro` | `DATE` | Data do registro da garantia. |
| `vl_declarado` | `DECIMAL(18,2)` | Valor declarado da garantia na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_renegociacao`

Origem direta na Silver `silver.credito.renegociacao`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_renegociacao` | `STRING` | Identificador do evento de renegociação. |
| `id_contrato` | `STRING` | Identificador do contrato. |
| `dt_renegociacao` | `DATE` | Data do evento de renegociação informado. |
| `cd_resultado` | `STRING` | Código do resultado informado na origem. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.credito.ft_cobranca`

Origem direta na Silver `silver.credito.cobranca`.

O vínculo com o contrato passa por `ft_parcela`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_cobranca` | `STRING` | Identificador da ação de cobrança. |
| `id_parcela` | `STRING` | Identificador da parcela. |
| `dt_cobranca` | `DATE` | Data da ação de cobrança. |
| `cd_canal` | `STRING` | Código do canal de cobrança. |
| `cd_resultado` | `STRING` | Código do resultado informado na origem. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

## Mercado e tesouraria

### `gold.mercado.dm_serie`

Origem direta na Silver `silver.mercado.serie`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_serie` | `BIGINT` | Código da série no SGS do Banco Central. |
| `nm_serie` | `STRING` | Nome da série. |
| `cd_grupo` | `STRING` | Grupo da série (CAMBIO ou JUROS). |
| `cd_unidade` | `STRING` | Código da unidade de medida da série. |
| `nm_fornecedor` | `STRING` | Nome do fornecedor da série. |
| `url_fonte` | `STRING` | URL oficial registrada para a série. |
| `cd_licenca` | `STRING` | Identificação da licença registrada na origem. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.mercado.ft_cambio`

Origem direta na Silver `silver.mercado.observacao` e `silver.mercado.serie`.

Unidade BRL por USD. As séries 10813 e 1 identificam compra e venda, respectivamente.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_serie` | `BIGINT` | Código da série no SGS do Banco Central. |
| `dt_referencia` | `DATE` | Data de referência do registro. |
| `vl_observado` | `DECIMAL(18,6)` | Valor publicado na unidade da série. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.mercado.ft_juros`

Origem direta na Silver `silver.mercado.observacao` e `silver.mercado.serie`.

Consulte `dm_serie.cd_unidade` pelo `cd_serie`. O recorte inclui taxas em percentual ao dia e ao ano.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_serie` | `BIGINT` | Código da série no SGS do Banco Central. |
| `dt_referencia` | `DATE` | Data de referência do registro. |
| `vl_observado` | `DECIMAL(18,6)` | Valor publicado na unidade da série. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.mercado.dm_instrumento`

Origem direta na Silver `silver.mercado.instrumento`.

`cd_moeda` é a moeda de cotação do instrumento.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_instrumento` | `STRING` | Identificador do instrumento. |
| `nm_instrumento` | `STRING` | Nome do instrumento. |
| `cd_classe` | `STRING` | Código da classe do instrumento informado na origem. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.mercado.dm_carteira`

Origem direta na Silver `silver.mercado.carteira`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_carteira` | `STRING` | Identificador da carteira. |
| `nm_carteira` | `STRING` | Nome da carteira. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `gold.mercado.ft_posicao`

Origem direta na Silver `silver.mercado.posicao`.

O lote guarda quantidades declaradas no arquivo de posições. A moeda de cotação vem de `dm_instrumento`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_carteira` | `STRING` | Identificador da carteira. |
| `id_instrumento` | `STRING` | Identificador do instrumento. |
| `dt_posicao` | `DATE` | Data da posição informada. |
| `qt_posicao` | `DECIMAL(18,6)` | Quantidade do instrumento na posição informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

## Referências na Silver

### `silver.credito.tipo_garantia`

Catálogo sintético de tipos de garantia.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `cd_tipo_garantia` | `STRING` | Código do tipo de garantia. |
| `nm_tipo_garantia` | `STRING` | Nome do tipo de garantia. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |

### `silver.mercado.operacao`

Registro sintético de operações de tesouraria.

Carteira e instrumento podem ser consultados em `gold.mercado.dm_carteira` e `gold.mercado.dm_instrumento`.

| Coluna | Tipo SQL | Significado |
| --- | --- | --- |
| `id_operacao` | `STRING` | Identificador da operação. |
| `id_carteira` | `STRING` | Identificador da carteira. |
| `id_instrumento` | `STRING` | Identificador do instrumento. |
| `dt_operacao` | `DATE` | Data da operação informada. |
| `cd_lado` | `STRING` | Lado informado (COMPRA ou VENDA). |
| `qt_operacao` | `DECIMAL(18,6)` | Quantidade de instrumentos na operação. |
| `vl_preco` | `DECIMAL(18,6)` | Preço unitário informado na moeda indicada. |
| `cd_moeda` | `STRING` | Código da moeda informada. |
| `id_artefato` | `STRING` | Identificador do artefato de origem do registro. |
| `nr_registro` | `BIGINT` | Posição do registro no artefato segundo a numeração do lote. |
