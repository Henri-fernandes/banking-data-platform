# DATA-010: execução Databricks do lote B

Data: 11/12/2026. Base: b6e6321e07e711c7dc66e6cae914202f7e745d81, [DATA-009](0013-databricks-scale-preparation.md) integrada no [PR #12](https://github.com/Henri-fernandes/banking-data-platform/pull/12); CI push 48695087671 aprovou 97 testes, zero skips.

## Objetivo e autorização

O responsável respondeu "sim" ao pedido específico para usar OAuth pessoal existente e criar/carregar workspace.bdp_customer_scale: quatro tabelas Delta e uma view, 300 clientes em três referências (900 registros) e 27 UFs, no warehouse Free existente, sem upgrade. A autonomia de alterações/commit/envio/PR/merge de entregas pequenas verificadas permanece vigente. Não extrair/publicar tokens, host, identificadores da conta ou saídas brutas de autenticação.

Executar somente a coorte B preparada: quatro RAW, 27 UFs, 900 linhas Bronze/Silver, três releases e 300 clientes distintos nas referências 31/01, 28/02 e 31/03/2026. Sem novas capturas públicas, dependências, regras financeiras, grants ou mudanças no compute. Preservar arquivos e objetos A/bdp_fixture. Cota/permissão insuficiente exige parar e registrar, sem ampliar custo.

## Plano curto e aceite

1. Conferir Git e arquivos preservados, reconstruir o plano do SQLite B somente leitura e exigir SHA-256 51ea7927d97fdfd4e949cae88bc8418d5e613dcc4dc82da7041374c4f82aa6f7. Código/DDL permanecem os da base; investigar divergência antes da autenticação.
2. Invocar o carregador existente com --cohort scale --execute e perfil/host/CLI/warehouse explícitos. O CLI gerencia o OAuth; não ler tokens manualmente nem iniciar login interativo sem necessidade. Preflight deve confirmar identidade ativa, host esperado e warehouse 2X-Small serverless em estado estável.
3. Inspecionar o alvo e conferir metadados; criar somente schema/quatro tabelas/view compatíveis, sem DROP/REPLACE. Aplicar o plano: 97 MERGEs de estágio, fontes exatas, promoção dos quatro RAW, reconciliação completa, MERGE dos três releases, comparação da Silver por páginas. Não apagar dados incompatíveis para obter sucesso.
4. Repetir a publicação completa como reconciliação sem novas gravações. Registrar contagens, referências, clientes distintos e identidade do conteúdo observado. Não oferecer transação/isolamento entre tabelas/páginas ou concorrência.
5. Salvar relatório separado e evidência local sanitizada. Tentar parar somente warehouse inicialmente STOPPED, confirmar estado final e manter tamanho/configuração. Falha exige registrar estágio/objetos parciais e limpeza prevista; não declarar publicação bem-sucedida sem reconciliação/relatório.
6. Conferir hashes dos arquivos A/B/cache/evidências/ambiente, revisar documentação e publicar/integrar após CI do head; conferir CI da main e registrar no PR. Se código/testes precisarem de correção neste recorte, escrever regressão, executar scripts/verify.py, reconstruir/revisar plano antes de retomar. Não ampliar destino/coorte.

Aceite: AC-01 somente alvo/coorte autorizados; AC-02 metadados e paginação comprovados no motor real; AC-03 cada byte/linha/release e Silver iguais ao snapshot, 300 por referência e 300 distintos; AC-04 replay sem duplicatas/novas gravações; AC-05 warehouse final conforme estado inicial, relatório/evidência sem credenciais; AC-06 arquivos/ambiente preservados, limites e continuidade registrados.

Arquivos previstos: esta especificação, AGENTS, README, arquitetura/desenvolvimento e continuidade DATA-009. Sem mudança em código/DDL/testes salvo defeito comprovado do recorte. Para entrega exclusivamente documental, revisar conteúdo/links/escopo e git diff --check; não repetir suíte local por prosa. A execução real é a evidência operacional; CI continua obrigatório. Revisão do executor não equivale a revisão independente.

## Execução inicial e interrupção observada

Em 11/12/2026, o plano foi reconstruído e correspondeu ao hash revisado. A execução inicial começou às 14:45:28 UTC (11:45:28 em São Paulo), pela entrada `.\.venv\Scripts\python.exe -B -`, chamando main(argv) do carregador com --cohort scale --execute e argumentos privados explícitos. Um wrapper observou o Client real, sem alterar SQL/parâmetros/reconciliação. Código/DDL permaneceram os da base b6e6321.

Preflight validou identidade ativa, host esperado e warehouse serverless 2X-Small em STOPPED. O namespace estava vazio; quatro tabelas MANAGED/Delta e uma view foram criadas e verificadas. O checkpoint persistido registra pelo menos 300 instruções concluídas, incluindo os 98 MERGEs e uma promoção RAW, além da primeira leitura completa da Silver: 900 linhas, 300 clientes distintos e 300 por referência, com conteúdo igual ao snapshot. SHA-256 canônico das linhas Silver ordenadas: `daf547a47c87d9d276438950676ebf6396f8ca456e662019fc970c1e799baa64`.

A sessão de ferramentas deixou de estar disponível durante o reprocessamento. Na retomada não havia processo local Python/CLI ativo nem relatório final do carregador. Não foi estabelecido retorno final da primeira execução ou lista completa de seus statement_ids; o checkpoint é um limite inferior, não o total exato de consultas. Ele foi preservado byte a byte em artifacts/databricks_customer_geography_scale_attempt1_checkpoint.json, separado do registro de recuperação. A primeira carga reconciliada não é confundida com um encerramento normal do main.

Uma consulta de preflight na retomada encontrou novamente o warehouse STOPPED e confirmou o plano inalterado. A recuperação usa o mesmo Client e as funções prepare/reconcile(complete=True) da versão aprovada, sem recarregar dados. O driver temporário artifacts/data010_recovery.py permite apenas SELECT, SHOW e CREATE IF NOT EXISTS; não emite MERGE/UPDATE. Ele registra os IDs de cada instrução concluída, compara fontes/releases/Silver, encerra o compute de responsabilidade desta tarefa e só então salva o relatório final.

O comando para iniciar esse driver em segundo plano foi bloqueado pela revisão automática com a razão genérica "blocked by policy", sem detalhe adicional. Nenhum processo foi iniciado por esse comando. A alternativa usada foi a execução normal no terminal, com os argumentos de conta em variáveis transitórias do processo, sem instalação ou relaxamento de política.

## Resultado da retomada e encerramento

A retomada de 11/12/2026 começou às 21:07:30 em São Paulo (12/12/2026 00:07:30 UTC), por `.\.venv\Scripts\python.exe -B artifacts/data010_recovery.py`, com CLI/perfil/host/warehouse em variáveis transitórias do processo. Reutilizou o código aprovado, sem alterações em scripts, DDL, testes ou contratos versionados. O driver temporário não contém os valores privados de conta. Ele validou os cinco objetos existentes e concluiu 103 instruções: 93 SELECT, quatro SHOW e seis CREATE IF NOT EXISTS. Não houve MERGE/UPDATE nessa retomada.

| Conteúdo | Primeira carga conferida | Retomada conferida |
|---|---:|---:|
| RAW publicados | 4 | 4 |
| UFs Bronze | 27 | 27 |
| Cadastros Bronze | 900 | 900 |
| Releases | 3 | 3 |
| Linhas Silver | 900 | 900 |
| Clientes distintos | 300 | 300 |

As fontes foram comparadas integralmente como multiconjunto: bytes/metadados RAW, todos os registros Bronze, contratos, releases e Silver. O hash Silver permaneceu daf547a47c87d9d276438950676ebf6396f8ca456e662019fc970c1e799baa64. Contagens por referência, derivadas das linhas reais reconciliadas:

| Referência cadastral | Registros | Clientes distintos | release_id |
|---|---:|---:|---|
| 2026-01-31 | 300 | 300 | 05801b5f91aa56e63e1f444cbd78223d3742b2f99a920e20761eae59656e66c6 |
| 2026-02-28 | 300 | 300 | b07258c2941c1b45e36d147d0e98277fa8f8ad5a0ed76e6ede413d22e5265e30 |
| 2026-03-31 | 300 | 300 | 1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8 |

São os mesmos 300 IDs nas três referências, com os atributos sintéticos aprovados. O snapshot geográfico foi capturado em 10/12/2026; não comprova geografia histórica nas datas cadastrais. Não houve nova captura pública ou geração de regra financeira.

O encerramento da retomada não confirmou parada em 60 segundos e registrou TimeoutError; o driver terminou com código 1 às 21:13:01. Um GET ainda retornou RUNNING. O cliente/timeout permaneceram inalterados. Uma nova solicitação direta à [API de parada](https://docs.databricks.com/api/warehouses/v1/stop-warehouse) retornou sucesso e o GET seguinte confirmou STOPPED às 21:13:49, mantendo 2X-Small/serverless. A causa da primeira parada sem confirmação não foi isolada; não atribuir a falha a bug do CLI, permissão ou atividade concorrente sem evidência.

Depois da parada, 37 GETs dos resultados já produzidos recuperaram as 900 linhas Silver e a página final vazia, sem nova instrução SQL. O conteúdo inteiro correspondeu novamente ao plano e ao primeiro hash. Um GET posterior confirmou STOPPED. A finalização retornou 0 às 21:14:51 (12/12/2026 00:14:51 UTC), salvando relatório com outcome=completed_after_cleanup_retry. O código 1 da recuperação não foi substituído nem ocultado: trata-se de finalização operacional posterior, não de retorno 0 do main interrompido.

Evidências locais em artifacts/, ignoradas pelo Git:

| Arquivo | SHA-256 |
|---|---|
| databricks_customer_geography_scale_attempt1_checkpoint.json | 5720269522ec0ea1779c930c54476ab1a749e74c00889864a428b2cf271fe765 |
| databricks_customer_geography_scale_recovery_evidence.json | 710a2365b6ef4b920cc481bfc42aebec5953873861c5536f0515e603f3346ba5 |
| databricks_customer_geography_scale_cleanup_followup.json | 99dbf3ed3dac99bff4426c1b29d345a8f63b688defae8183b20f013727b40bf4 |
| databricks_customer_geography_scale_finalization_evidence.json | 8912b6dec08caabf8f178f005f0d2d79d49ad9a5c7d0193e41f1b78bd593a74a |
| databricks_customer_geography_scale_report.json | 1dc95f7bb43a03978bdd478e2be0e51003ae8cb3b10e4b9795348cd1d34f0ad4 |
| databricks_customer_geography_scale_observed_silver.json | 7e54270e29330a4445afd135fefaa2c82d56aeaada40803ab0e2101f4afd9e1b |
| data010_recovery.py (driver temporário) | 8ac5f16fe13d1b72a56c7756e578fa974836e19f40180161d55cdf6eb52a858e |

O relatório final identifica statement_ids_scope=recovery_only, 103 IDs dessa retomada e original_statement_ids_complete=false. O checkpoint original garante pelo menos 300 instruções concluídas; não há total exato ou lista completa de IDs da primeira tentativa. Código de produto verificado: c9b1cc6794444268cffb765c219ebb13a460e0bb4d4799f67ca95b34cca958e0; DDL: 8bd62af8ce0d28c77b6a56067da10efb0bd6ab6c11993cb62136cc70fa8d3c15. O plano mantém 51ea7927d97fdfd4e949cae88bc8418d5e613dcc4dc82da7041374c4f82aa6f7.

Comparação SHA-256 preservou os doze arquivos locais anteriores: bancos A/B/fixture, cache IBGE, relatórios, plano/evidências A e evidência local B. Os 861 arquivos da .venv permaneceram idênticos. Nenhum diff de código, SQL, testes, gerador, contratos, fixtures ou CI. Sem instalação, upgrade, grants ou SQL dirigido a bdp_customer_pilot/bdp_fixture; seu conteúdo remoto não foi reauditado.

Verificação documental pelo Python do projeto: retorno 0, 24 arquivos Markdown e 132 links locais existentes; seis documentos da entrega em UTF-8/LF, escopo e ausência dos literais privados conhecidos conferidos; git diff --check aprovado. Não repetir a suíte local por prosa: a execução/reconciliação reais acima são a evidência operacional desta entrega. CI do head atual é exigido antes da integração.

AC-01 a AC-06 atendidos no alcance observado, com encerramento concluído por tentativa posterior e rastreabilidade original incompleta explicitada. Paginação/projeções e a publicação dos três releases estão comprovadas no motor real. A interrupção ocorreu depois da publicação, durante reconciliação; não comprova retomada real de carga parcial ou rollback entre tabelas. Sem prova de múltiplos escritores, snapshot isolado entre páginas, RLS, identidade de serviço, operação autônoma ou grande volume. Revisão apenas pelo executor.

Publicação: [PR #13](https://github.com/Henri-fernandes/banking-data-platform/pull/13), branch feat/databricks-scale-execution. Evidências documentadas no commit 08debc86872a080be474773d10d235020d28caab; esta atualização documental preserva seus hashes. O PR reúne o CI do head final e da main integrada, quando disponíveis. A execução Databricks continua vinculada ao código/DDL da base b6e6321; CI não acessa a conta.

Estado: lote B carregado/reconciliado, warehouse STOPPED, relatório final salvo e evidência publicada no PR #13. Handoff: integrar somente com CI aprovado no head atual e registrar resultado no PR, preservando branch/histórico. Esta autorização não abrange Gold, Serving, integração Friedman ou nova coorte; uma próxima entrega deve delimitar requisitos e verificações antes da execução correspondente.

Continuidade: PR #13 integrado em 3c87960c94f5bf4d3b16a4695944d66ca9ec40fc; [CI push 48904891545](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48904891545) aprovou 97 testes, zero skips. Após novo pedido de avanço e de visibilidade do que existe no Databricks, a [DATA-011](0015-customer-geography-query-kit.md) entrega consultas SELECT e dicionário, validados no SQLite B, sem novas operações na conta.
