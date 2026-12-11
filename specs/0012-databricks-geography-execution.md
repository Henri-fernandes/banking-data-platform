# DATA-008: execução Databricks do lote A

Data: 10/12/2026. Base: d283a0fc9b49fd017e2f4c83198bdb9cf62033ae, [DATA-007](0011-databricks-geography-preparation.md) integrada no [PR #10](https://github.com/Henri-fernandes/banking-data-platform/pull/10). CI push 48690379027: 88 testes aprovados, zero skips.

## Autorização e objetivo

O responsável respondeu "sim" ao pedido: usar o OAuth pessoal existente para criar/carregar workspace.bdp_customer_pilot, com quatro tabelas Delta, uma view, três clientes sintéticos e 27 UFs, pelo warehouse Free existente, sem upgrade. A autorização específica complementa a autonomia vigente de commit/envio/PR/merge para entregas pequenas verificadas. Não publicar host, perfil pessoal, identificadores da conta, tokens ou saídas brutas de autenticação.

Resultado esperado: materializar o plano preparado da DATA-007, reconciliar cada linha/byte e repetir a carga sem duplicatas. Recorte: dois RAW, 27 UFs, três clientes na referência 2026-01-31, um release e três linhas Silver. Usar somente o snapshot A existente, sem nova captura pública, dependências ou regras financeiras. Preservar lote B, bdp_fixture, arquivos locais anteriores e ambiente Python. Não modificar grants, tamanho/plano de compute ou recursos fora do alvo. Indisponibilidade por cota/permissão não autoriza upgrade.

## Plano de execução

1. Conferir checkout e hashes do snapshot/plano/código/DDL. Regerar o plano offline e exigir o SHA-256 preparado f7c73151abf5c36a7cf58953ab03513103160ef6dfa109fd5260d8574ef927c4. Se houver divergência, investigar antes de executar.
2. Usar o CLI já disponível com o perfil pessoal existente; ele gerencia o OAuth, sem extrair tokens. Confirmar identidade ativa, host esperado e warehouse existente serverless 2X-Small, em estado estável. Não iniciar login interativo por conta própria se a sessão falhar.
3. Executar scripts/databricks_customer_geography.py com --execute e argumentos explícitos. O protocolo preparado verifica metadados, cria somente schema/quatro tabelas/view se ausentes, carrega RAW pending e Bronze, reconcilia, promove RAW, reconcilia fontes, publica release e compara toda a Silver. Repetir a carga e conferir o mesmo resultado.
4. Salvar relatório local separado. Confirmar encerramento se o warehouse estava STOPPED antes; preservar RUNNING se já estava em uso. Em falha, registrar estágio/objetos parciais e tentar a limpeza prevista; não apagar objetos/dados para obter sucesso.
5. Registrar comandos sanitizados, retornos, contagens, hashes e limites. Conferir preservação dos arquivos e documentação. Caso a execução revele defeito no carregador dentro deste recorte, corrigir com teste de regressão e scripts/verify.py, reconstruir/revisar plano antes de retomar; não ampliar a coorte ou alvo.
6. Publicar evidências e continuidade em entrega pequena; conferir CI do head antes de integrar e CI da main integrada. Sem código alterado, a evidência local principal é a execução real, e a revisão documental não exige repetir a suíte local.

Aceite: AC-01 somente alvo/coorte autorizados; AC-02 metadados Delta/view compatíveis; AC-03 conteúdo integral igual ao snapshot e um release; AC-04 replay idempotente; AC-05 warehouse final conforme estado inicial e evidência salva sem credenciais; AC-06 arquivos preexistentes preservados, resultados/limites/handoff públicos sanitizados. A execução normal não demonstra isolamento entre tabelas, falha real/interrupção, identidade de serviço, RLS, Gold ou integração com Friedman.

Arquivos previstos: esta especificação, continuidade DATA-007, AGENTS, README e documentação de arquitetura/desenvolvimento. Código/DDL/testes da DATA-007 permanecem intactos salvo defeito comprovado no recorte. Revisão do executor não é revisão independente.

## Execução e evidências

Em 10/12/2026, das 22:37:42 às 22:40:41 no horário de São Paulo (UTC: 11/12/2026, 01:37:42 a 01:40:41), o plano foi executado com retorno 0. Código Python, DDL, testes e contratos permaneceram os da main d283a0fc9b49fd017e2f4c83198bdb9cf62033ae. Somente documentação foi alterada nesta branch.

Entrada: `.\.venv\Scripts\python.exe -B -`, com wrapper de observação chamando databricks_customer_geography.main(argv). O wrapper reutilizou o Client real, acrescentando registro de estado inicial/final e progresso, sem alterar SQL, parâmetros ou reconciliação. Argumentos sanitizados equivalentes para reprodução autorizada:

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_customer_geography.py --execute --catalog workspace --cli '<CLI existente>' --profile '<perfil autorizado>' --host '<host autorizado>' --warehouse '<warehouse existente>' --expected-plan-sha256 f7c73151abf5c36a7cf58953ab03513103160ef6dfa109fd5260d8574ef927c4
```

O plano reconstruído antes da execução correspondeu exatamente ao plano revisado. O CLI existente gerenciou o OAuth pessoal; tokens e saída bruta de autenticação não foram extraídos/publicados. Preflight confirmou identidade ativa, host esperado e warehouse serverless 2X-Small em STOPPED. A primeira consulta information_schema.tables retornou zero objetos no alvo. Foram criados os quatro objetos MANAGED/Delta e a view, com verificação real de tipos, nulabilidade e definição. As 65 instruções SQL de preparo/carga/replay concluíram sem erro.

| Conteúdo reconciliado | Primeira carga | Replay |
|---|---:|---:|
| Artefatos RAW publicados | 2 | 2 |
| UFs Bronze | 27 | 27 |
| Clientes Bronze | 3 | 3 |
| Releases | 1 | 1 |
| Linhas Silver | 3 | 3 |

Cada passagem comparou conteúdo integral com o snapshot, incluindo bytes/hashes e metadados RAW, registros Bronze, release e todas as linhas Silver. Release: `0192e594b24eaaafcf2a60c82c626f4a338a5340e2d1ca2539a4acbb036545d9`. A repetição não produziu duplicatas ou um novo release.

| Cliente sintético | Tipo | UF | Estado | Região | Referência cadastral |
|---|---|---|---|---|---|
| DEMO-001 | PF | SP | São Paulo | Sudeste | 2026-01-31 |
| DEMO-002 | PJ | RJ | Rio de Janeiro | Sudeste | 2026-01-31 |
| DEMO-003 | PF | RJ | Rio de Janeiro | Sudeste | 2026-01-31 |

O snapshot IBGE foi capturado anteriormente em 10/12/2026, SHA-256 7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596, 2.446 bytes. O CSV sintético v2 tem SHA-256 74e519b0562ad05a392a27818ea3ff15e48d63dcc1477b50d48f1c6a8fa6d002, 82 bytes. A referência do cadastro não transforma esse snapshot em histórico geográfico de janeiro. Nenhuma nova captura pública foi realizada.

A rotina encerrou o warehouse e confirmou STOPPED. Após o término, três GETs de API releeram os resultados da primeira/última instrução e o estado do warehouse: zero objetos iniciais, Silver exata e STOPPED com tamanho 2X-Small/serverless mantido. Essa releitura usou resultados já produzidos, sem nova instrução SQL ou reinício do warehouse.

Arquivos de evidência locais ignorados pelo Git:

| Arquivo em artifacts/ | SHA-256 |
|---|---|
| databricks_customer_geography_report.json | daa06d7a45b0863e598259598ba461528e59d3652451f7ebd09ab0939dfd467c |
| databricks_customer_geography_execution_evidence.json | 0133398a4d579c433631eab7f0117454ac6938c8e3eb3310d29c354c61332eef |
| databricks_customer_geography_readback_evidence.json | 274bcba310936e084952a802d527a2b5e04aae39be2859defc3ac947cd915d8f |

databricks_customer_geography_execution_evidence.json registra horários UTC, retorno 0, 65 instruções, estado STOPPED antes/depois e hashes do código/DDL. O relatório principal contém os statement_ids para rastreabilidade local. Hash do código: 5d24405227d630298247be021637a0288c32a7051ae9f4caf17341b52d5fda05; DDL: 8bd62af8ce0d28c77b6a56067da10efb0bd6ab6c11993cb62136cc70fa8d3c15. Nenhuma dessas evidências locais é dependência do produto ou da documentação pública.

Comparação SHA-256 após a execução preservou sete arquivos anteriores: bancos e relatórios A/B, cache IBGE, banco do fixture e relatório Databricks anterior. Os 861 arquivos da .venv permaneceram idênticos. Git confirmou nenhum diff em scripts, SQL, testes, contratos, fixtures ou CI. Não houve instalação, upgrade, grants ou SQL direcionado a bdp_fixture/lote B; não foi feita uma nova auditoria do conteúdo remoto do fixture anterior.

Verificação documental pelo Python do projeto: saída 0, 22 arquivos Markdown e 120 links locais existentes; os seis documentos da entrega usam UTF-8/LF, escopo e ausência dos literais privados conferidos, evidências de execução consistentes. git diff --check aprovado. A suíte local não foi repetida por alteração exclusivamente documental; a execução real acima é a evidência operacional desta entrega. A suíte de CI continua obrigatória antes da integração.

AC-01 a AC-06 atendidos no alcance observado. Carga normal/replay e metadados do alvo estão comprovados no motor real, sob a identidade pessoal atual. Falha/interrupção desse protocolo permanece simulada; sem evidência de concorrência, transação entre tabelas, RLS, identidade de serviço, operação autônoma ou capacidade de grande volume. Não extrapolar esta carga a um produto financeiro ou ao lote B. Revisão apenas pelo executor.

Publicação: [PR #11](https://github.com/Henri-fernandes/banking-data-platform/pull/11), branch feat/databricks-geography-execution, evidências documentadas no commit 9cc67401c6164d9bb2dd17e3477d86916c713fb7. O PR reúne os resultados de CI do head final e da main integrada, quando disponíveis. A execução Databricks continua vinculada ao código/DDL da base d283a0f; CI não acessa a conta.

Estado: lote A carregado e reconciliado no Databricks, warehouse encerrado, evidências publicadas no PR #11. Handoff: integrar somente com CI aprovado no head atual e registrar resultado no PR, preservando branch/histórico. Próxima evolução técnica sugerida: preparar o lote B remoto em entrega própria; criar/carregar outra coorte exige delimitar e autorizar seu escopo antes de executar. Não iniciar a expansão automaticamente a partir desta autorização do lote A.

Continuidade: PR #11 integrado em 3737e93cffd131aa176cde372a34709bc2e68453; [CI push 48692744207](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48692744207) aprovou 88 testes, zero skips. O responsável confirmou avançar na preparação dos 300 clientes; a [DATA-009](0013-databricks-scale-preparation.md) delimita essa extensão offline. Esta evidência real permanece vinculada ao plano/código A executados, sem conceder autorização remota ao B.
