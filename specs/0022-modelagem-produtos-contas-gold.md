# DATA-018 — proposta de modelagem para produtos, contas e Gold

## Estado e escopo

O responsável definiu que este projeto prepara e publica as bases. Identidade, acesso e integração do aplicativo ficam no projeto Friedman. A base comprovada no Databricks tem quatro tabelas Delta e uma view, com clientes sintéticos, UFs do IBGE e rastreabilidade das publicações. O lote B contém os mesmos 300 clientes em três referências mensais, totalizando 900 linhas. [Evidência da publicação](0020-layer-domain-execution.md)

Produtos, contas, titulares, calendário dimensional, fatos, datamarts e Gold são etapas propostas. A execução atual cobre RAW, Bronze e Silver. Serving é uma possibilidade de arquitetura para casos de consumo definidos. A camada de IA, incluindo agentes, busca vetorial e embeddings, fica fora deste recorte. [Arquitetura de referência](../docs/architecture.md)

## Primeira entrega proposta — cadastro de produtos e calendário

| Destino proposto | Grão e chave | Campos iniciais e fonte |
|---|---|---|
| `bronze.cadastro.produto` | Uma linha de origem por artefato e código de produto | Código, nome, categoria e chave do artefato. CSV sintético e versionado, com exemplos de conta corrente e poupança para validar o relacionamento futuro com contas. |
| `silver.cadastro.produto` | Um produto por código no cadastro publicado | `cd_produto`, `nm_produto`, `cd_categoria`, `id_artefato`. A Silver é a referência operacional para validar o produto das contas. |
| `gold.auxiliar.dm_data` | Uma linha por dia, chave `dt_data` | Data, ano, mês, dia e indicador de fim do mês, gerados localmente. De 01/01 a 31/03/2026 são 90 dias e três fins de mês. Calendário civil basta para a primeira entrega. |

O CSV terá **dois exemplos sintéticos** e será preservado em RAW com o mecanismo de artefatos. O contrato do produto vai exigir código único, nome e categoria preenchidos e rastreabilidade até o arquivo original. O replay do mesmo arquivo deve reproduzir o cadastro sem duplicar produtos. Tarifas, taxas, saldo, remuneração e regras de elegibilidade dependem de requisitos recebidos. A primeira entrega local demonstra os três destinos propostos. Sua publicação no Databricks depende de escopo operacional próprio.

## Depois do cadastro de produtos

| Etapa | Destinos candidatos | Decisão ou dependência |
|---|---|---|
| Cadastro e titularidade | `silver.cadastro.conta` e `silver.cadastro.conta_titular` | Uma linha por conta na primeira tabela, com vínculo a produto. A segunda registra o vínculo entre conta e cliente, com vigência se histórico fizer parte do recorte. Confirmar se haverá contas conjuntas e como a titularidade muda. |
| Dimensões | `gold.cadastro.dm_cliente`, `gold.cadastro.dm_produto` e `gold.cadastro.dm_conta` | Definir as dimensões junto com o primeiro fato. Cliente já tem base na Silver. Para cada dimensão, definir se o fato aponta para a versão da data de referência ou para o cadastro vigente. |
| Fatos | `gold.contas.ft_movimento` ou `gold.contas.ft_saldo_diario` | Um movimento por linha ou uma posição por conta e dia. Escolher com base no primeiro uso e receber as regras de data, sinal, estorno e saldo. |

O cadastro de contas tem dois grãos: uma linha por conta e uma linha por vínculo entre conta e cliente. Em 15/12/2026, o responsável dispensou o terceiro grão de periodicidade. A posição mensal e sua view saíram do plano de evolução de contas. A data da publicação cadastral continua como referência de linhagem para a titularidade.

A relação proposta é **produto → conta** e **cliente ↔ conta** por meio da titularidade. Pela preferência do responsável, `auxiliar` é o schema da Gold para dimensões compartilhadas, começando pelo calendário. `cadastro` e `contas` agrupam os objetos dos seus domínios. A Gold reúne dimensões (`dm_`), fatos (`ft_`) e datamarts. Cada datamart pode ser composto por tabelas ou views no schema do seu domínio. [Decisão de arquitetura 0001](../docs/decisions/0001-layer-catalog-naming.md)

## Primeiro lote local

O responsável confirmou os nomes curtos e pediu avanço. O [CSV versionado](../fixtures/produtos/v1.csv) contém dois produtos sintéticos. O [carregador](../scripts/produtos_calendario.py) aplica o contrato de três campos, valida o arquivo antes de abrir o banco e grava RAW, Bronze, Silver e calendário em uma transação SQLite. Bronze preserva o vínculo com os bytes do CSV. Silver usa o código como chave e referencia a linha Bronze correspondente. O calendário usa datas civis de 01/01 a 31/03/2026.

Na raiz do projeto, execute `.\.venv\Scripts\python.exe -B scripts/produtos_calendario.py`. A saída padrão é `artifacts/produtos_calendario.sqlite3`. Nesse banco, `bronze_produto`, `silver_produto` e `dm_data` são as representações locais dos três destinos propostos. O replay confere o conteúdo integral sem gravar. Um CSV diferente requer outro banco nesta versão.

O lote local está implementado. A publicação no Databricks depende de autorização para os objetos remotos, incluindo o catálogo `gold` e o schema `gold.auxiliar`. Contas, fatos e datamarts entram em entregas posteriores com requisitos próprios.

Verificação local com o Python do projeto sobre o banco produzido pelo comando acima. A carga publicou dois produtos, 90 datas e três fins de mês. A leitura confirmou os bytes e o hash do CSV em RAW, os nomes em Silver e a integridade das chaves estrangeiras. O replay preservou os bytes do banco. Um código duplicado e um CSV divergente retornaram erro e preservaram o banco anterior. Autoavaliação do executor. O Databricks e as permissões dos destinos seguem pendentes de verificação quando houver execução autorizada.

A [DATA-019](0023-produtos-databricks.md) publicou e reconciliou posteriormente os produtos e o calendário no Databricks Free.

A [DATA-020](0024-contas-titularidade-local.md) demonstra localmente o recorte de contas e titularidade.
