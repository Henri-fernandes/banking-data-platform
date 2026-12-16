# DATA-029 — base de movimentos de conta

O cadastro já relaciona [contas e titulares](0031-gold-cadastro-contas.md), [clientes e produtos](0032-gold-cliente-produto.md) e [calendário](0023-produtos-databricks.md). A próxima proposta adiciona a primeira fonte de eventos do domínio de contas. O objetivo é disponibilizar uma base de movimentos individuais para consumo posterior. A definição de indicadores e o consumo no aplicativo seguem no Friedman.

## Fonte, período e volume V1

O [CSV sintético V1](../fixtures/movimentos/v1.csv) tem 12 movimentos em 25, 27, 30 e 31 de março de 2026 para `CTA-001`, `CTA-002` e `CTA-003`. Os movimentos `MOV-005` e `MOV-006` pertencem à mesma conta e data. O CSV é a fonte dos identificadores, datas e valores nominais do ensaio. A moeda é BRL. As dimensões já publicadas fornecem as referências de conta e data. A base pública de UFs permanece ligada ao cadastro do cliente.

| Objeto proposto | Tipo, grão e chave |
| --- | --- |
| `raw.ingestao.movimento` | Tabela. Um arquivo original por `id_artefato`, com bytes, hash e identificação da fonte. |
| `bronze.contas.movimento` | Tabela. Uma linha de origem por `(id_artefato, nr_registro)`, com os valores do CSV. |
| `silver.contas.movimento` | Tabela. Uma linha por `id_movimento`, com os campos tipados e a origem da linha. |
| `gold.contas.ft_movimento` | View. Uma linha por `id_movimento`, projetada da Silver, com chaves para conta e data. |

## Contrato técnico V1

Campos V1 de Silver e Gold: `id_movimento`, `id_conta`, `dt_movimento`, `vl_movimento`, `cd_moeda`, `id_artefato` e `nr_registro`. O valor é o decimal do arquivo, com até 16 dígitos inteiros e até duas casas decimais, em ponto decimal e com sinal opcional. O SQLite armazena a projeção Silver como texto decimal com duas casas para preservar a precisão. A data é ISO `AAAA-MM-DD` e registra o dia informado pela fonte. `nr_registro` é a posição do registro a partir de 1, após o cabeçalho. Significado do sinal, crédito e débito, datas contábeis, estornos, regras de saldo e indicadores aguardam requisitos versionados do responsável. A V1 preserva os campos recebidos e a linhagem através das camadas.

- `id_conta` referencia o cadastro de contas e `dt_movimento` referencia `gold.auxiliar.dm_data.dt_data`. A titularidade continua disponível pela ponte conta–cliente. A conta conjunta pode ter vários titulares, enquanto cada movimento pertence a uma única conta.
- A validação deve conferir os campos obrigatórios, o formato de data e decimal, o código de moeda do lote e a unicidade de `id_movimento`. Conta, data ou moeda fora do recorte devem impedir a publicação do lote. A comparação deve conferir as 12 linhas, seus campos e a linhagem até os bytes do CSV.
- A primeira entrega de implementação é local, em SQLite, com valores decimais preservados sem arredondamento. O replay do mesmo arquivo deve manter as 12 linhas e a mesma evidência de origem. Duas linhas com a mesma conta e data e IDs diferentes devem aparecer como dois movimentos. Um ID duplicado e um movimento com referência inexistente devem ser recusados sem alterar a saída anterior.
- A publicação no Databricks Free requer autorização específica para OAuth, warehouse, eventuais schemas `bronze.contas` e `silver.contas` e os quatro objetos propostos. O recorte usa os privilégios vigentes. Consumo por outras identidades, regras financeiras e datas de posição exigem requisitos próprios.

## Evidência da proposta

Em 15/12/2026, na base Git `74af7ff`, `.\.venv\Scripts\python.exe -B -` leu os CSVs existentes e abriu o calendário SQLite em leitura. Retornou 0 e confirmou as três contas, os dois titulares de `CTA-002` e a presença das quatro datas propostas no calendário.

## Carga local verificada

Após aprovação do recorte, o [carregador](../scripts/movimentos.py) aplicou o [DDL SQLite](../sql/local/006_movimentos.sql) na base Git `2443e96`. Com `artifacts/contas.sqlite3` e `artifacts/produtos_calendario.sqlite3` preparados, execute `.\.venv\Scripts\python.exe -B scripts/movimentos.py` da raiz. O destino padrão é `artifacts/movimentos.sqlite3`, com `raw_artefato`, `bronze_movimento`, `silver_movimento` e `ft_movimento`. O carregador lê as referências em modo somente leitura.

A carga e o replay retornaram 0. A conferência em bancos temporários, com `.\.venv\Scripts\python.exe -B artifacts/data029_verify.py`, também retornou 0. Comparou os bytes e o SHA-256 do CSV em RAW, todos os campos das 12 linhas no fato, a linhagem até Bronze e a integridade das chaves estrangeiras. Confirmou que `MOV-005` e `MOV-006` ficaram em linhas separadas, e que o limite decimal foi preservado. As recusas de ID duplicado, conta ou data fora do recorte, referência ausente, moeda divergente, precisão ou escala inválidas, substituição do lote e saída apontando para uma entrada preservaram os bancos existentes. Duas execuções concorrentes no mesmo destino resultaram em uma carga e um replay, ambos com sucesso. Autoavaliação do executor.

O comando `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0, com 118 testes aprovados e um skip por falta de privilégio para criar symlink no Windows.

## Preparação da publicação no Databricks Free

O [DDL 015](../sql/databricks/015_movimentos.sql) define `bronze.contas` e `silver.contas`, as três tabelas Delta e a view. A Silver e o fato usam `DATE` e `DECIMAL(18,2)`. A Bronze preserva os valores recebidos como texto. O [preparador](../scripts/databricks_movimentos.py) compara o CSV e as referências com todo o snapshot SQLite em modo somente leitura. Reutiliza o gerador de `MERGE` parametrizado do projeto e gera `artifacts/databricks_movimentos_plan.json`. O RAW leva os bytes originais e a leitura compara a representação hexadecimal integral com o plano.

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_movimentos.py
```

A execução remota usa `--execute`, `--cli`, `--profile`, `--host`, `--warehouse` e `--expected-plan-sha256` após autorização específica. Ela confere os catálogos e schemas, a identidade dos objetos presentes e as três contas e quatro datas da Gold antes de gravar. Em ordem, valida a criação e o conteúdo de RAW, Bronze e Silver e só então publica o fato. A retomada aceita destinos vazios ou exatamente reconciliados. Conteúdo divergente impede escrita. Uma segunda passagem exige todos os destinos completos e compara conteúdo e referências em leitura. O relatório registra as operações e o estado final do warehouse em `artifacts/databricks_movimentos_report.json`.

Na base `28d7c6d`, duas execuções locais do preparador retornaram 0 e produziram o mesmo plano com 12 movimentos, SHA-256 `39ae480596305c2595b867cc228b0fe8b0340f8f414b6aa8fe0f1b758cb26271`. A simulação com um cliente em memória retornou 0 e conferiu criação, carga, replay e retomada com RAW já carregado. Verificou também recusa sem escrita em três casos, incluindo colisão de identidade, conteúdo divergente e releitura de lote incompleto. Uma chamada com hash divergente retornou 1 antes da autenticação. As verificações foram feitas pelo executor. O parser SQL, os metadados e a publicação reais no Databricks dependem da execução autorizada.

## Execução no Databricks Free

Em 15/12/2026, na base Git `fa4f4ba`, o responsável autorizou o uso do OAuth e warehouse existentes para criar os dois schemas previstos, publicar os quatro objetos e validar o lote. O preparador regenerou o plano com o hash revisado. O comando `.\.venv\Scripts\python.exe -B scripts/databricks_movimentos.py --execute`, com os parâmetros autorizados e o mesmo `--expected-plan-sha256`, retornou 0. As 21 declarações registradas concluíram e o relatório ficou em `artifacts/databricks_movimentos_report.json`, ignorado pelo Git.

| Objeto publicado | Linhas reconciliadas |
| --- | ---: |
| `raw.ingestao.movimento` | 1 artefato original |
| `bronze.contas.movimento` | 12 |
| `silver.contas.movimento` | 12 |
| `gold.contas.ft_movimento` | 12 |

Foram criados `bronze.contas` e `silver.contas`. A verificação conferiu os bytes do CSV, o conteúdo integral de cada destino, a identidade dos objetos, as três contas e as quatro datas. A segunda passagem retornou zero operações de escrita e confirmou os mesmos resultados. O warehouse começou e terminou em `STOPPED`. Autoavaliação do executor. O próximo recorte de consumo ou de fatos adicionais depende dos requisitos correspondentes.
