# DATA-032 — referências públicas de mercado

O próximo lote acrescenta referências públicas de juros e câmbio. As quatro séries vêm do Sistema Gerenciador de Séries Temporais (SGS) do Banco Central do Brasil. O recorte de 01/01 a 30/06/2026 reaproveita os 181 dias de `gold.auxiliar.dm_data`, conforme o [lote de crédito](0034-base-credito.md). A consulta preliminar usou a API pública com datas inicial e final e retornou 547 observações.

| Código SGS | Série | Unidade preservada | Observações |
| --- | --- | --- | ---: |
| 1 | Dólar americano, venda | BRL por USD | 122 |
| 10813 | Dólar americano, compra | BRL por USD | 122 |
| 11 | Selic observada | Percentual ao dia | 122 |
| 432 | Meta Selic do Copom | Percentual ao ano | 181 |

O catálogo do lote registra código, nome, unidade, fornecedor, URL oficial e licença identificada no catálogo da fonte. [BCB — dólar venda](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario) · [BCB — dólar compra](https://dadosabertos.bcb.gov.br/dataset/10813-taxa-de-cambio---livre---dolar-americano-compra) · [BCB — Selic](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic) · [BCB — Meta Selic](https://dadosabertos.bcb.gov.br/dataset/432-taxa-de-juros---meta-selic-definida-pelo-copom)

## Grãos, chaves e linhagem

| View Gold proposta | Grão e chave | Volume da amostra |
| --- | --- | ---: |
| `gold.mercado.dm_serie` | Uma linha por código `cd_serie`. | 4 |
| `gold.mercado.ft_cambio` | Uma cotação por `(cd_serie, dt_referencia)`, com compra e venda identificadas pela série. | 244 |
| `gold.mercado.ft_juros` | Uma observação por `(cd_serie, dt_referencia)`, com a unidade identificada no catálogo. | 303 |

Cada fato referencia `dm_serie` pelo código do SGS e `gold.auxiliar.dm_data` pela data. O valor observado usa `DECIMAL(18,6)` e preserva a escala necessária aos valores obtidos. As datas seguem as observações devolvidas por cada série. A preparação deve manter as lacunas do calendário de publicação. Conversão de taxa, preenchimento de datas, spreads e cálculo de risco dependem de requisitos de consumo próprios.

## Carga proposta

- `raw.ingestao.sgs` recebe quatro originais JSON e o catálogo técnico versionado, com ID, hash, bytes, URL e data de captura. O catálogo técnico é preparado no projeto. As séries têm origem pública do BCB. Os arquivos capturados e os relatórios de execução ficam no diretório de artefatos ignorado pelo Git.
- `bronze.mercado.serie` e `bronze.mercado.observacao` preservam os atributos de origem. `silver.mercado.serie` e `silver.mercado.observacao` tipam datas e valores, conferem códigos, chaves e unidades e guardam o identificador do artefato e a posição do registro. As três views Gold partem da Silver. O lote totaliza cinco tabelas e três views.
- A carga local confirma bytes, hashes, datas, quantidades por série e igualdade entre Silver e a projeção Gold. A ingestão rejeita duplicidade, resposta incompleta e valores fora do contrato. O replay usa a captura reconciliada. Uma revisão posterior na fonte exige outro recorte de publicação com evidência própria.
- A publicação proposta usa OAuth e warehouse Free existentes com os privilégios vigentes. Inclui a criação de `bronze.mercado`, `silver.mercado` e `gold.mercado` se ausentes, as cinco tabelas e as três views. As mutações ficam nos objetos novos. Na releitura, conferir as quantidades e todo o conteúdo publicado e confirmar `STOPPED` se o warehouse começou parado.

## Evidência da proposta

Em 17/12/2026, na base Git `c8bd531`, `.\.venv\Scripts\python.exe -B -` consultou em memória as quatro URLs públicas usando `api.bcb.gov.br/dados/serie/bcdata.sgs.<codigo>/dados` e filtros de data. O comando retornou 0. Confirmou datas únicas por série no período, valores decimais finitos de até seis casas e as mesmas datas em compra e venda. As 122 observações de cada série 1, 10813 e 11 vão de 02/01 a 30/06. A série 432 tem as 181 datas de 01/01 a 30/06. Os números registram a resposta observada na preparação. A próxima etapa, após autorização do lote, é congelar as fontes e validar a implementação antes de publicar.

## Captura e validação local

Na base Git `e980a08`, `.\.venv\Scripts\python.exe -B scripts/mercado.py` retornou 0 na captura e no replay. A [definição das séries](../metadata/sgs.v1.json) registra fornecedor, unidade, licença e referência oficial. O [carregador](../scripts/mercado.py) congela as quatro respostas em `artifacts/sgs_2026_s1.json` e publica `artifacts/mercado.sqlite3` com o [DDL local](../sql/local/009_mercado.sql). O replay usa a captura congelada. Os valores no SQLite são textos decimais de seis casas.

O ensaio em banco temporário com `.\.venv\Scripts\python.exe -B -` retornou 0 e reconciliou os cinco originais, os hashes, as 547 observações e as unidades. Confirmou que o replay preserva o banco byte a byte e que resposta incompleta, data duplicada, data fora do período e escala excedente são rejeitadas. O verificador do projeto retornou 0, com 118 testes aprovados e um skip de symlink no Windows.

O [publicador Databricks](../scripts/databricks_mercado.py) gera um plano a partir do snapshot verificado. O SHA-256 revisado é `d66202c58eaccab84191b98c574a0737abb56f268790e38ce037d5c0db38da5e`. A Bronze decodifica os originais JSON em RAW e usa a posição no array para manter o vínculo com cada observação. O plano compara todos os campos por hash de linha agrupado pelo artefato. [Função `from_json`](https://docs.databricks.com/aws/en/sql/language-manual/functions/from_json) · [Função `posexplode`](https://docs.databricks.com/aws/en/sql/language-manual/functions/posexplode)

## Execução no Databricks Free

Em 17/12/2026, o responsável autorizou o lote completo. `.\.venv\Scripts\python.exe -B scripts/databricks_mercado.py --execute`, com o perfil, host e warehouse autorizados e o hash do plano, retornou 0. A carga criou `bronze.mercado`, `silver.mercado` e `gold.mercado` e publicou cinco tabelas e três views. A releitura confirmou cinco originais, 547 observações em Bronze e Silver, quatro séries na dimensão, 244 cotações em `ft_cambio` e 303 taxas em `ft_juros`.

O relatório em `artifacts/databricks_mercado_report.json` registrou 38 declarações, com 20 escritas limitadas à criação dos schemas e aos oito destinos novos. A releitura foi somente leitura e confirmou os hashes, os campos e as unidades das fontes, bem como as 181 datas do calendário existente. O warehouse iniciou e terminou em `STOPPED`. Autoavaliação do executor. Consumo por outras identidades e cálculos de mercado seguem em escopo próprio.
