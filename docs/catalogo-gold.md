# Catálogo da Gold

O catálogo reúne os 19 objetos Gold publicados no Databricks Free, uma tabela Delta e 18 views. Os volumes abaixo correspondem aos lotes registrados nas evidências. O [kit SQL de consulta](../sql/databricks/016_gold_consultas.sql) contém quatro SELECTs para conferir contas, contratos, séries de mercado e posições de tesouraria.

O [dicionário de colunas](dicionario-gold.md) detalha nomes, tipos SQL, unidades e origens diretas. Inclui os tipos de garantia e as operações consultados na Silver.

As quatro consultas do kit ficam versionadas em SQL. A criação de novas views depende de um uso recorrente ou de um contrato de acesso definido. [Decisão sobre o kit e a revisão das views](../specs/0039-views-analiticas-gold.md)

## Calendário, cadastro e contas

| Objeto | Tipo e grão | Chave do lote | Linhas |
| --- | --- | --- | ---: |
| `gold.auxiliar.dm_data` | Tabela Delta, um dia civil | `dt_data` | 181 |
| `gold.cadastro.dm_cliente` | View, um cliente da publicação de 31/03/2026 | `id_cliente` | 300 |
| `gold.cadastro.dm_produto` | View, um produto | `cd_produto` | 2 |
| `gold.contas.dm_conta` | View, uma conta | `id_conta` | 3 |
| `gold.contas.conta_titular` | View, um vínculo conta–cliente | `id_conta`, `id_cliente` | 4 |
| `gold.contas.ft_movimento` | View, um movimento | `id_movimento` | 12 |

O calendário vai de 01/01 a 30/06/2026. Contas, produtos e clientes são sintéticos. A geografia dos clientes usa a referência pública do IBGE. Ao ligar `conta_titular` a `dm_cliente`, compare também `id_publicacao_cliente` com `id_publicacao`. Cada movimento aponta para uma conta. O kit conta titulares e movimentos separadamente antes de juntar os resultados por conta. [Calendário](../specs/0034-base-credito.md) · [Cadastro](../specs/0032-gold-cliente-produto.md) · [Contas](../specs/0031-gold-cadastro-contas.md) · [Movimentos](../specs/0033-movimentos-conta.md)

## Crédito

| Objeto | Grão da view | Chave do lote | Linhas |
| --- | --- | --- | ---: |
| `gold.credito.dm_modalidade` | Uma modalidade | `cd_modalidade` | 2 |
| `gold.credito.ft_contrato` | Um contrato | `id_contrato` | 6 |
| `gold.credito.ft_parcela` | Uma parcela prevista | `id_parcela` | 18 |
| `gold.credito.ft_pagamento` | Um pagamento informado | `id_pagamento` | 12 |
| `gold.credito.ft_garantia` | Uma garantia registrada | `id_garantia` | 6 |
| `gold.credito.ft_renegociacao` | Uma renegociação informada | `id_renegociacao` | 4 |
| `gold.credito.ft_cobranca` | Uma ação de cobrança | `id_cobranca` | 12 |

Os dois lotes são sintéticos. Modalidade, cadastro do cliente e publicação identificam o contexto do contrato. Parcela, garantia e renegociação referenciam o contrato. Pagamento e cobrança referenciam a parcela. O kit agrupa as relações de um para muitos antes de montar uma linha por contrato. As colunas `qt_` dessa consulta contam registros presentes nas respectivas bases. [Contratos, parcelas e pagamentos](../specs/0034-base-credito.md) · [Garantias, renegociações e cobrança](../specs/0035-eventos-credito.md)

## Mercado e tesouraria

| Objeto | Grão da view | Chave do lote | Linhas |
| --- | --- | --- | ---: |
| `gold.mercado.dm_serie` | Uma série pública do BCB | `cd_serie` | 4 |
| `gold.mercado.ft_cambio` | Uma cotação por série e data | `cd_serie`, `dt_referencia` | 244 |
| `gold.mercado.ft_juros` | Uma observação de juros por série e data | `cd_serie`, `dt_referencia` | 303 |
| `gold.mercado.dm_instrumento` | Um instrumento | `id_instrumento` | 4 |
| `gold.mercado.dm_carteira` | Uma carteira | `id_carteira` | 2 |
| `gold.mercado.ft_posicao` | Uma posição informada por carteira, instrumento e data | `id_carteira`, `id_instrumento`, `dt_posicao` | 10 |

As séries do BCB preservam a unidade em `dm_serie`: BRL por USD, percentual ao dia e percentual ao ano. Cada observação referencia uma série pelo código SGS. Operações e posições são sintéticas e referenciam as dimensões de carteira e instrumento. A consulta de posições mostra as cotações públicas de compra e venda em colunas separadas, pela data da posição. [Séries públicas](../specs/0036-referencias-mercado.md) · [Tesouraria](../specs/0037-tesouraria.md)

## Acesso e conferência

As três linhas de tipos de garantia e as 16 operações de tesouraria estão disponíveis em `silver.credito.tipo_garantia` e `silver.mercado.operacao` para identidades autorizadas nessa camada. [Retirada das projeções Gold](../specs/0039-views-analiticas-gold.md#retirada-aprovada)

As evidências registram o acesso do responsável no Databricks Free. O kit usa a identidade e as permissões já disponíveis no workspace. O acesso do Friedman e de outros consumidores depende do contrato de consumo e das permissões aprovadas para cada identidade. Os quatro SELECTs foram conferidos no Databricks Free e os resultados corresponderam aos lotes locais em SQLite. [Escopo e verificação das consultas](../specs/0038-catalogo-gold.md)

## Verificação local

Com os oito snapshots dos lotes disponíveis em `artifacts`, execute na raiz:

```powershell
.\.venv\Scripts\python.exe -B scripts/verify_gold.py
```

O comando abre os snapshots em leitura e retorna JSON com os volumes dos 19 objetos, as contagens de linhas conferidas em 29 vínculos, os resultados das quatro consultas e o SHA-256 do kit. Confere chaves, calendário, referências de cliente e publicação, moeda nos vínculos previstos, unidades das séries e cotações das posições. A verificação inclui os caminhos Silver de tipos de garantia e operações. `--artifacts` permite usar outro diretório de snapshots. O vínculo com cada origem está na evidência da publicação do lote correspondente.

O verificador compara as chaves das quatro consultas com as bases de origem. Confere titulares e movimentos por conta, parcelas e demais registros por contrato e as cotações de compra e venda de cada posição pela data e pela série SGS.

Para reconstruir os snapshots da versão publicada, disponibilize `ibge_states_capture.json` e `sgs_2026_s1.json` em `artifacts` e execute:

```powershell
.\.venv\Scripts\python.exe -B scripts/prepare_gold.py
.\.venv\Scripts\python.exe -B scripts/verify_gold.py --artifacts artifacts/gold-local
```

O primeiro comando usa as capturas congeladas e os fixtures do repositório. Ele publica `artifacts/gold-local` depois que a conferência passa. `--capture-dir` aponta para outra cópia das capturas e `--output-dir` escolhe um diretório de saída ainda inexistente. Os dois comandos funcionam offline. [Evidência da reconstrução](../specs/0038-catalogo-gold.md#reconstrução-local)

Em um clone novo, use as APIs públicas para recuperar o recorte do lote.

```powershell
.\.venv\Scripts\python.exe -B scripts/prepare_gold.py --public-sources
```

O modo consulta a referência de UFs do IBGE e as séries 1, 10813, 11 e 432 do Banco Central de janeiro a junho de 2026. Ele reconstrói os envelopes em memória com as datas históricas de captura e exige correspondência com os hashes publicados. Uma resposta alterada ou uma fonte indisponível interrompe a preparação antes de publicar os snapshots. O modo padrão continua offline. [API de UFs do IBGE](https://servicodados.ibge.gov.br/api/v1/localidades/estados?orderBy=id) · [Séries SGS do lote](../metadata/sgs.v1.json)

## Exportação em CSV

Com os snapshots em `artifacts`, execute na raiz do projeto.

```powershell
.\.venv\Scripts\python.exe -B scripts/export_gold.py
```

O comando gera `artifacts/gold-csv.zip` com os 19 objetos Gold e as duas referências Silver. Os caminhos no ZIP seguem `catalogo/schema/objeto.csv`. Cada CSV tem cabeçalho, codificação UTF-8, separador vírgula e linhas ordenadas pela chave do lote. As datas e os decimais preservam a representação dos snapshots. Campos nulos são gravados como células vazias. Ao importar em uma planilha, use o [dicionário](dicionario-gold.md) para escolher os tipos, especialmente para códigos e valores decimais.

O `manifesto.json` registra o objeto, o caminho, o volume e o SHA-256 de cada CSV, além do relatório de validação dos snapshots. `--artifacts` permite exportar os snapshots de outro diretório. `--output` indica outro arquivo novo. A publicação requer um sistema de arquivos com suporte a hard links, como NTFS. A exportação funciona offline e fica em `artifacts` por padrão.

## Banco SQLite para consulta

Para explorar as mesmas 21 bases em um único arquivo, execute na raiz.

```powershell
.\.venv\Scripts\python.exe -B scripts/export_gold.py --format sqlite
```

Abra `artifacts/gold.sqlite3` no seu cliente SQLite. Os nomes mantêm o caminho do Databricks como um identificador único. Use aspas duplas ao redor do nome completo.

```sql
SELECT c.id_conta, p.nm_produto, t.id_cliente
FROM "gold.contas.dm_conta" AS c
JOIN "gold.cadastro.dm_produto" AS p
    ON p.cd_produto = c.cd_produto AND p.id_artefato = c.id_artefato_produto
JOIN "gold.contas.conta_titular" AS t
    ON t.id_conta = c.id_conta
ORDER BY c.id_conta, t.id_cliente;
```

O banco aplica as chaves primárias do lote. As datas ISO e os decimais permanecem como texto para preservar os valores dos snapshots, e as colunas inteiras continuam numéricas. Antes de publicar, o comando compara o conteúdo e os resultados das quatro consultas do kit com os snapshots. `--artifacts` e `--output` também funcionam neste formato.

Use `--with-originacao` com `--format sqlite` para gerar um arquivo separado que inclui as três tabelas locais de propostas, decisões e vínculos com contratos. [Pacote local com originação](../specs/0040-originacao-credito.md#consulta-em-um-único-sqlite)
