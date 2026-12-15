# DATA-021 — plano de publicação de contas e titularidade

Base Git `eb3afed`. O responsável pediu avanço após a carga local da [DATA-020](0024-contas-titularidade-local.md). Esta entrega prepara a publicação no Databricks para autorização específica. O [SQL 007](../sql/databricks/007_contas.sql) materializa apenas o lote fixo validado em SQLite.

| Destino Delta | Linhas | Chave lógica |
|---|---:|---|
| `raw.ingestao.conta` | 2 originais | Artefato |
| `bronze.cadastro.conta` | 3 contas | Artefato e conta |
| `bronze.cadastro.conta_titular` | 4 vínculos | Artefato, conta e cliente |
| `silver.cadastro.conta` | 3 contas | Conta |
| `silver.cadastro.conta_titular` | 4 vínculos | Conta e cliente |

A tabela RAW dedicada contém os bytes e os hashes dos dois CSVs. Os cinco destinos usam os catálogos e schemas existentes. As três contas referenciam o cadastro de produtos da DATA-019. Os titulares referenciam a publicação `1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8`, de 31/03/2026, revisão 1. A conta `CTA-002` tem dois titulares. O recorte representa uma posição cadastral, com vigência e regras financeiras reservadas a demandas próprias.

## Sequência operacional proposta

1. Conferir o hash do plano e o replay local. Usar o OAuth e o warehouse Free existentes, mediante autorização da execução. Conferir identidade, host, estado inicial do warehouse e os namespaces existentes. Exigir ausência explícita dos cinco destinos antes das criações. Colisão ou erro ambíguo interrompe a sessão.
2. Executar as três consultas iniciais e comparar todos os campos retornados com as referências locais. Exigir os dois produtos com seus artefatos, a publicação exata de 31/03/2026 e os clientes `DEMO-001`, `DEMO-002` e `DEMO-003` nessa publicação. Qualquer divergência interrompe antes do DDL.
3. Criar as cinco tabelas Delta e conferir nome, proprietário, formato e marcador `bdp.contas.version=1`. Carregar e conferir integralmente RAW e Bronze, incluindo bytes e hashes. Publicar Silver na ordem conta e titularidade. Conferir as duas tabelas campo a campo, inclusive as chaves de linhagem e a conta conjunta. O plano usa armazenamento gerenciado e mantém o escopo de escrita nas cinco tabelas novas.
4. Repetir os cinco SELECTs das tabelas de destino para provar a releitura. Os INSERTs compõem uma carga inicial de execução única. Em falha ou resultado incerto, consultar estado e identificadores antes de qualquer retomada. Registrar as 23 declarações previstas, resultado e limites. Se o warehouse começou parado, solicitar a parada e confirmar STOPPED.

## Evidência local e pendência

A conferência com `.\.venv\Scripts\python.exe -B -` retornou 0. Um SQLite em memória executou os SELECTs, a carga e os vínculos usando os três bancos de origem abertos em leitura. A adaptação para SQLite substituiu os nomes qualificados, a cláusula Delta e a função `unhex` por equivalentes locais. As três consultas de referência e as cinco tabelas bateram integralmente com as origens. Os três SQLite conservaram os hashes anteriores.

SHA-256 do SQL conferido `2e00ad0e5870b5327a4dc1f3edc5ccab9ebd802090d2a3cdd16eef86dfcb30cf`. Autoavaliação do executor. A confirmação de privilégios, Spark, Delta e releitura remota depende da execução autorizada. Próximo passo permitido após a preparação é a revisão deste plano.

## Resultado no Databricks

O responsável respondeu “avance” ao pedido específico de execução no Databricks Free. A sessão ocorreu em 15/12/2026, das 13:06:50 às 13:09:14 (São Paulo), a partir da main `7eb5923`, com o SHA-256 do SQL registrado acima.

O replay local com `.\.venv\Scripts\python.exe -B scripts/contas.py` retornou 0. A execução com `.\.venv\Scripts\python.exe -B artifacts/data021_execute.py` reutilizou o transporte da DATA-016 e conferiu os namespaces, a ausência dos destinos e as três consultas de referência antes do DDL. As cinco tabelas gerenciadas foram confirmadas por proprietário, formato Delta e marcador. Os dois CSVs em RAW, as contas e os vínculos em Bronze e os registros em Silver corresponderam integralmente ao lote SQLite. Os hashes dos três bancos de origem permaneceram idênticos.

A execução retornou 0 com 23 declarações concluídas, sendo cinco CREATE, cinco INSERT e 13 SELECT. As últimas cinco foram a releitura completa dos destinos. Silver contém três contas, quatro vínculos e três clientes distintos, com dois titulares na conta `CTA-002`. O warehouse começou e terminou em STOPPED. O checkpoint `artifacts/data021-execution.json` está no diretório ignorado pelo Git. A conferência foi feita pelo executor.

A [DATA-022](0026-contas-mes.md) propõe o primeiro recorte analítico e confere localmente a contagem por produto. A publicação atual representa uma posição cadastral em 31/03/2026. Histórico, movimentação e saldo exigem escopo próprio.
