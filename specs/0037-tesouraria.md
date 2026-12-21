# DATA-033 — bases de tesouraria

A publicação inicial está registrada abaixo. As operações seguem disponíveis em `silver.mercado.operacao` após a [simplificação da Gold](0039-views-analiticas-gold.md#retirada-aprovada).

O próximo lote propõe quatro bases em `gold.mercado`: instrumentos, carteiras, operações e posições informadas. O domínio já conta com [câmbio e juros públicos do Banco Central](0036-referencias-mercado.md) e com datas até junho de 2026. As novas fontes são quatro CSVs sintéticos de tesouraria, com eventos e posições de abril a junho.

| View proposta | Grão e chave | Volume e principais campos |
| --- | --- | --- |
| `gold.mercado.dm_instrumento` | Um instrumento por `id_instrumento`. | 4 instrumentos sintéticos, com nome, classe e moeda de cotação. |
| `gold.mercado.dm_carteira` | Uma carteira por `id_carteira`. | 2 carteiras sintéticas, com código e nome. |
| `gold.mercado.ft_operacao` | Uma operação de origem por `id_operacao`. | 16 registros, com carteira, instrumento, data, lado, quantidade, preço unitário e moeda informados. |
| `gold.mercado.ft_posicao` | Uma posição informada por `(id_carteira, id_instrumento, dt_posicao)`. | 10 posições, com quantidade e data da captura de origem. |

As operações e posições referenciam carteira e instrumento pelos respectivos IDs. As datas apontam para `gold.auxiliar.dm_data`. A posição vem de um arquivo próprio, com datas de observação pontuais em 08/04, 12/05 e 23/06. O lote inclui duas operações do mesmo instrumento e carteira em um único dia e posições da mesma combinação em datas diferentes. O preço informado preserva a moeda de cotação do instrumento. As séries públicas de câmbio continuam acessíveis pela data para futuros usos com regras aprovadas.

## Fontes, destinos e validação

- `raw.ingestao.tesouraria` guarda os quatro originais com bytes e hash. `bronze.mercado` e `silver.mercado` recebem `instrumento`, `carteira`, `operacao` e `posicao`. `gold.mercado` recebe as quatro views. São nove tabelas e quatro views novas nos schemas existentes.
- Bronze mantém os campos do CSV e a posição do registro. Silver confere chaves, códigos, datas, campos obrigatórios e referências, com `DECIMAL(18,6)` para quantidades e preços. A Gold projeta os grãos acima e carrega os campos `id_artefato` e `nr_registro`. Os rótulos de classe e lado ficam como atributos da fonte.
- A carga local deve confirmar as 32 linhas de negócio, a linhagem e as cardinalidades. Uma chave duplicada, referência ausente, data fora do calendário ou moeda de operação divergente deve impedir a publicação. O replay deve produzir o mesmo conteúdo. O preço, a quantidade e a posição são valores de origem. Valoração, conversão cambial, conciliação de posição por operações e métricas de risco dependem de requisitos versionados.
- A execução proposta usa OAuth e warehouse Databricks Free existentes, com os privilégios vigentes e escritas apenas nos 13 destinos listados. A releitura deve confirmar conteúdo, datas e referências. Se o warehouse começar parado, confirmar `STOPPED` ao final. Grants e consumo pelo Friedman ficam em escopo próprio.

## Evidência da proposta

Em 17/12/2026, na base Git `ba38195`, `.\.venv\Scripts\python.exe -B -` leu os snapshots SQLite de crédito e mercado e retornou 0. Confirmou o calendário de 181 dias, a presença das três datas propostas e as cotações de compra e venda nessas datas. A próxima etapa após autorização é implementar, validar e publicar os quatro conjuntos em lote.

## Implementação local

Na base Git `7588115`, foram implementados os quatro CSVs de `fixtures/tesouraria`, o [carregador](../scripts/tesouraria.py) e o [DDL local](../sql/local/010_tesouraria.sql). Com `artifacts/credito.sqlite3` preparado, `.\.venv\Scripts\python.exe -B scripts/tesouraria.py` retornou 0 na carga e no replay de `artifacts/tesouraria.sqlite3`. A referência de calendário é lida em modo somente leitura. O SQLite preserva quantidades e preços em texto decimal com seis casas. O lote usa BRL e USD e registra os lados de origem `COMPRA` e `VENDA`.

A conferência em banco temporário com `.\.venv\Scripts\python.exe -B -` retornou 0. Confirmou quatro arquivos originais e 32 registros, dois negócios com a mesma carteira, instrumento e data, três posições da mesma combinação em datas diferentes e o preço exato `80.250001` em `OPE-012`. Sete entradas inválidas foram recusadas, incluindo duplicidades, falta de carteira ou instrumento, data fora do recorte, moeda incompatível e escala excedente. O replay e as recusas preservaram o arquivo existente. A suíte do projeto retornou 0, com 118 testes aprovados e um skip de symlink no Windows.

O [publicador Databricks](../scripts/databricks_tesouraria.py) gerou o plano `f0e792bbbae143c23b757f72327e8c7e325953909d35bbe26600f1d9aea9322e`. O plano prevê 13 objetos novos, nove `MERGE` parametrizados e chave composta na posição. O calendário e as cotações são consultados em leitura. Os planos locais de crédito, eventos de crédito e referências do SGS conservaram os hashes anteriores após o reúso do publicador.

## Execução no Databricks Free

Em 17/12/2026, o responsável aprovou a implementação e publicação do lote completo. O comando `.\.venv\Scripts\python.exe -B scripts/databricks_tesouraria.py --execute`, com os parâmetros autorizados e o hash revisado, retornou 0. A execução usou os schemas existentes, confirmou as 181 datas e as cotações de compra e venda das três datas de posição. Em seguida, publicou nove tabelas Delta e quatro views.

| View publicada | Linhas reconciliadas |
| --- | ---: |
| `gold.mercado.dm_instrumento` | 4 |
| `gold.mercado.dm_carteira` | 2 |
| `gold.mercado.ft_operacao` | 16 |
| `gold.mercado.ft_posicao` | 10 |

O relatório em `artifacts/databricks_tesouraria_report.json` registrou 52 declarações e 22 escritas limitadas aos 13 objetos do lote. A releitura conferiu todos os campos em modo somente leitura, incluindo os bytes dos quatro CSVs em RAW, e o warehouse começou e voltou a `STOPPED`. Autoavaliação do executor. Valoração, métricas de risco e acesso de consumidores seguem em escopo próprio.
