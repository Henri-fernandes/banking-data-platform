# Migração cadastral por camada/domínio

Estado: plano e carregador preparados localmente na [DATA-015](../specs/0019-layer-domain-loader-preparation.md). O catálogo raw já existe pelo teste da DATA-013. Os destinos abaixo ainda não receberam DDL ou dados dessa migração no Databricks. O [guia atual](customer-geography.md) continua descrevendo os objetos realmente carregados.

## Recorte concreto para autorização futura

Usar OAuth pessoal e warehouse Free existentes, sem upgrade, novo compute, armazenamento externo ou grants. Conferir host/identidade ativa e warehouse 2X-Small/serverless estável. O plano requer raw existente, com owner/comentário correspondentes ao teste anterior. Prepara bronze e silver, depois os cinco schemas raw.ingestao, bronze.referencia, bronze.cadastro, silver.controle e silver.cadastro, com comentários próprios e sem LOCATION. Objetos existentes precisam de propriedade e marcadores compatíveis; colisões/erros ambíguos interrompem antes de qualquer mutação. Novas criações não usam IF NOT EXISTS, para recusar uma colisão concorrente.

| Destino | Conteúdo do lote B preservado |
|---|---|
| raw.ingestao.artefato | Quatro originais com bytes, IDs, hashes e metadados |
| bronze.referencia.uf | 27 UFs vinculadas ao artefato público |
| bronze.cadastro.cliente | 900 cadastros sintéticos: 300 clientes em três referências |
| silver.controle.publicacao | Três publicações com os dois artefatos e contratos fixados |
| silver.cadastro.cliente_uf | View com 900 registros relacionados |

A carga parte do SQLite B validado localmente, reconstruído contra o gerador versionado. Não consulta/copia tabelas antigas pela conta. O snapshot inclui captura geográfica de 10/12/2026 e referências cadastrais de 31/01, 28/02 e 31/03/2026, sem alegar geografia histórica ou eventos bancários. O plano inclui todos os valores esperados; tratá-lo como artefato de dados local ignorado pelo Git.

## Preparar e conferir, sem conta

Na raiz do projeto:

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_layer_domain.py
```

Lê somente artifacts/customer_geography_scale_pilot.sqlite3 e grava artifacts/databricks_layer_domain_scale_plan.json. --database e --plan-output permitem caminhos próprios; o snapshot, saídas e fontes precisam ser distintos. Arquivo de saída de outra aplicação é recusado. Nenhum transporte é instanciado no modo padrão.

O [mapeamento físico](../metadata/customer_geography_layout.v1.json) cobre os 26 aliases, destinos e chaves aprovados. O [DDL](../sql/databricks/004_customer_geography_layer_domain.sql) preserva ordem/tipos/nulabilidade e usa os marcadores semântico v1 e layout layer_domain_pt_v1. O hash do plano inclui conteúdo esperado e hashes de código/contratos/configuração/DDL/semente; uma mudança exige reconstruir e revisar o plano. Testes não substituem aprovação para usar credenciais ou criar recursos.

## Execução futura, somente após autorização específica

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_layer_domain.py --execute --cli 'C:\caminho\databricks.exe' --profile BANKING_DATA_PLATFORM --host 'https://<workspace>.cloud.databricks.com' --warehouse '<warehouse-id>' --expected-plan-sha256 '<hash-do-plano-revisado>'
```

O hash é comparado ao plano reconstruído antes de autenticar. O executor verifica todos os recursos/conteúdo acessíveis antes da primeira criação; objetos alheios ou dados divergentes não são adotados/reparados silenciosamente. Publicação existente exige o lote integral e a view correspondente. Novos objetos são conferidos novamente antes de carregar.

As fontes entram com RAW pending; após comparar todas as fontes com o snapshot, promove RAW e confere novamente, então insere as três publicações em um MERGE. A reconciliação compara valores/bytes e a view integral, com páginas de uma linha RAW e até 25 para os demais objetos. O replay completo não emite CREATE/MERGE/UPDATE. O executor pressupõe um escritor e não fornece isolamento entre páginas ou transação envolvendo catálogos/tabelas.

Uma falha antes da publicação pode deixar objetos/fontes pendentes. Uma retomada exige nova conferência de metadata e conteúdo, aceitando somente subconjuntos idênticos; releases parciais ou divergentes interrompem. Não repetir uma sessão com resultado desconhecido automaticamente. O transporte registra IDs retornados em memória e solicita cancelamento de uma declaração pendente após erro; uma falha de envio sem ID permanece inconclusiva e exige inspeção antes de retomar. O relatório de sucesso não sobrescreve evidência anterior quando a execução falha.

Se o warehouse começou parado e houve SQL, solicita parada e confirma STOPPED; uma segunda solicitação/acompanhamento ocorre se a primeira não confirmar. Estado final não confirmado faz o processo falhar. Se começou RUNNING, não envia parada. Saída em artifacts/databricks_layer_domain_scale_report.json, ignorada pelo Git; IDs/identidade/storage não devem ser publicados nas evidências públicas.

Os lotes atuais, grants, contratos semânticos e leitores/escritores antigos são preservados. O carregador novo não renomeia, remove ou aponta consumidores automaticamente. A transição de consultas/escrita deve ser proposta após a reconciliação real; Gold financeiro continua dependente de requisitos próprios.
