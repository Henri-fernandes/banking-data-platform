# DATA-007: preparação Databricks do lote A

Data: 10/12/2026. Base: 4d141f7ded7b8e3f84e8dc150b6b7e16ecd300c9, DATA-006 integrada no PR #9; CI push 48686446963 aprovou 76 testes, zero skips.

## Autorização e limite

Após o lote B, o responsável pediu avançar para preparar o piloto para Databricks. O escopo desta entrega é código/DDL/plano e testes offline. Não autoriza usar OAuth, consultar a conta, iniciar warehouse ou criar objetos remotos. A autonomia Git continua vigente. O uso de credenciais e os novos objetos serão submetidos em uma autorização específica depois de preparados, conforme AGENTS. Não instalar dependências nem usar cota paga.

Destino previsto: catálogo explícito (plano padrão workspace), schema bdp_customer_pilot, quatro tabelas Delta raw_artifact, bronze_state_reference, bronze_customer_reference e dataset_release, mais a view silver_customer_geography. Somente o lote A: dois artefatos, 27 UFs, três clientes, um release e três linhas Silver. Lote B e bdp_fixture não entram na carga.

## Plano e decisões

1. sql/databricks/002_customer_geography.sql prepara os cinco objetos e o schema, sem DROP, REPLACE, grants, external locations ou novas configurações de compute. Marcadores bdp.customer_geography.version=1 identificam as tabelas; não supor enforcement de PK/FK em Delta.
2. scripts/databricks_customer_geography.py valida somente leitura o banco A: application_id/versão/schema, dois RAW publicados, CSV v2 exato, tipos/hash/bytes/linhas da UF e clientes, contrato, release e saída Silver completa. Recusar lote B, fixtures antigos e qualquer conteúdo fora do recorte antes de instanciar cliente/autenticar.
3. Reutilizar Client/merge_rows de databricks_customer_fixture.py, sem alterar o carregador antigo. Nenhum token lido/exibido. Plano determinístico local inclui DDL, SQL parametrizado em pequenos blocos, dados/coorte/hashes e etapas. Parâmetros de origem são dados, sem instruções executáveis. Não aceitar um arquivo de plano externo como programa.
4. Por padrão, gerar artifacts/databricks_customer_geography_plan.json e resumo, sem cliente/CLI. Execução futura exige --execute, perfil/host/warehouse explícitos e --expected-plan-sha256 igual ao plano reconstruído; a flag não substitui autorização humana. Catálogo tem identificador simples; schema é fixo. Plano/relatório não podem substituir banco, código, entradas ou arquivos de outra aplicação.
5. No modo remoto futuro, confirmar identidade/host/warehouse existente serverless 2X-Small. Inspecionar namespace, tipos/Delta, marcadores, colunas/nulabilidade e definição da view antes de reutilizar objetos; recusar incompatibilidade, sem apagar dados para obter sucesso. Ler dados existentes e admitir somente subconjuntos exatos da coorte; release existente exige conteúdo completo e coerente.
6. RAW entra pending; MERGE UF/cliente em blocos limitados; conferir conteúdo exato. Promover RAW após reconciliação e conferir de novo. Só então MERGE do release; conferir metadados e toda Silver. Essas operações não são transação entre tabelas. Falha anterior à publicação deixa dados recuperáveis sem release; não prometer isolamento contra outro escritor. Nunca atualizar registros históricos divergentes silenciosamente.
7. Repetir a carga e reconciliar novamente. Reutilizar limites/timeout/cancelamento do Client; resultados truncados recusados. Parar somente warehouse encontrado inicialmente STOPPED e usado pela execução; não alterar tamanho/plano/grants. Relatório remoto separado só após sucesso; erro de gravação não desfaz dados já publicados.
8. Testes antes da implementação: snapshot somente leitura/coorte, plano puro sem cliente, identificador/colisão/plano divergente, metadados incompatíveis, publicação bloqueada por falha, conteúdo/duplicatas/replay e limpeza, usando transporte simulado. Preparar o plano real com o snapshot A existente e confirmar hashes dos arquivos anteriores. Executar scripts/verify.py e CI do head atual antes de integrar.

Aceite: AC-01 plano offline concreto e determinístico do A; AC-02 recusa de snapshots fora do escopo e alvo incompatível; AC-03 SQL parametrizado/limitado e publicação apenas após reconciliação; AC-04 replay/erros exercitados por simulação; AC-05 arquivos/cota/credenciais preservados; AC-06 limites declarados e execução real pendente de autorização.

Arquivos: script/DDL/teste novos; AGENTS, README, arquitetura/desenvolvimento, continuidade DATA-006 e esta especificação. Não modificar scripts/DDL/contratos anteriores, fixtures ou CI.

Fontes oficiais consultadas em 10/12/2026: [Statement Execution](https://docs.databricks.com/api/statement-execution/v1/execute-statement), [CREATE TABLE](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using), [limites Free](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). Confirmam sintaxe/capacidades documentadas e restrições de compute; não comprovam permissões ou execução desta versão na conta.

## Execução e evidências

Em 10/12/2026, na branch feat/databricks-geography-preparation sobre a base acima, o carregador, DDL e testes foram implementados sem alterar os carregadores, contratos, fixtures ou CI anteriores. Revisão pelo próprio executor; não houve revisão independente.

- `.\.venv\Scripts\python.exe -B scripts/verify.py`: saída 0, CPython 3.12.10, 88 testes descobertos/executados, 87 aprovados e um skip de symlink por WinError 1314 no Windows local. Os 12 testes novos passaram. O transporte remoto é simulado; SQLite temporário, validação e geração do plano são reais. Os testes detectaram e motivaram a conferência de fontes completas depois da promoção RAW e a recusa de nulabilidade desconhecida antes de DDL.
- Preparação padrão executada duas vezes com o banco A existente e Client substituído por uma exceção caso fosse instanciado. Ambas retornaram 0 e produziram plano/resumo idênticos, sem CLI, OAuth, rede Databricks ou warehouse. O plano contém 46.137 bytes, seis DDLs, seis MERGEs (cinco de estágio e um de release) e uma promoção; maior comando Windows compilado: 6.559 caracteres. Contagens: dois RAW, 27 UFs, três clientes, um release, três linhas Silver.
- Plano local em artifacts/databricks_customer_geography_plan.json; resumo da preparação em artifacts/databricks_customer_geography_preparation_evidence.json. Ambos ignorados pelo Git. SHA-256 do plano: `f7c73151abf5c36a7cf58953ab03513103160ef6dfa109fd5260d8574ef927c4`. Esse hash vincula código, DDL, catálogo e snapshot; uma alteração exige reconstrução e nova revisão.
- Comparação por SHA-256 preservou os bancos/relatórios A e B, cache IBGE, fixture anterior e evidência Databricks anterior. Os 861 arquivos da .venv também permaneceram idênticos. Não houve instalação, nova captura pública, alteração de infraestrutura ou acesso a credenciais.
- Conferência de documentação: 21 arquivos Markdown, 114 links locais existentes; arquivos alterados UTF-8/LF, sintaxe Python e git diff --check aprovados. Esses comandos auxiliares usaram o interpretador do projeto.

Versão verificada por SHA-256:

| Arquivo | SHA-256 |
|---|---|
| scripts/databricks_customer_geography.py | 5d24405227d630298247be021637a0288c32a7051ae9f4caf17341b52d5fda05 |
| sql/databricks/002_customer_geography.sql | 8bd62af8ce0d28c77b6a56067da10efb0bd6ab6c11993cb62136cc70fa8d3c15 |
| tests/test_databricks_customer_geography.py | f7a3b7bf141b137b87057e4f14799c6fe13b6a1bde5fb1a4d18a5ddae48c3a71 |

AC-01 a AC-06 atendidos no alcance offline. DDL/MERGE não foram executados nem analisados por parser Spark; permissões, sintaxe efetiva do motor, cota disponível e leitura/publicação nessa conta permanecem sem prova nesta versão. A evidência real anterior de bdp_fixture não comprova os novos objetos. Não há transação ou isolamento entre tabelas.

Publicação: [PR #10](https://github.com/Henri-fernandes/banking-data-platform/pull/10), branch feat/databricks-geography-preparation. A implementação está no commit f870630; esta atualização documental preserva os hashes verificados. O PR concentra o resultado de CI do head final e da main integrada, quando disponíveis, sem atribuí-los ao teste local.

Estado: preparação offline verificada e publicada no PR #10; execução remota pendente. Handoff: integrar somente com CI aprovado no head atual e registrar o resultado no PR, preservando branch e histórico. Em seguida apresentar o pedido delimitado abaixo.

## Próxima autorização necessária

Solicitar autorização para usar o OAuth pessoal existente, consultar identidade/warehouse e criar/carregar somente workspace.bdp_customer_pilot: as quatro tabelas Delta e a view listadas nesta especificação, com três clientes sintéticos e 27 UFs do snapshot A. Usar o warehouse Free existente, sem upgrade/instalação/grants; tentar encerrá-lo se encontrado STOPPED e iniciado pela rotina. Conferir carga e replay, salvar evidência e preservar bdp_fixture e lote B. Indisponibilidade por cota ou permissão exige parar e registrar o impedimento. Não iniciar essa etapa sem resposta explícita: AGENTS exige autorização específica para credenciais e infraestrutura, fora da autonomia Git.

Continuidade: PR #10 integrado em d283a0fc9b49fd017e2f4c83198bdb9cf62033ae; [CI push 48690379027](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48690379027) aprovou 88 testes, zero skips. O responsável respondeu "sim" ao pedido delimitado de OAuth/novos objetos; a execução autorizada e suas evidências são registradas na [DATA-008](0012-databricks-geography-execution.md). A evidência offline desta especificação mantém seu alcance original.
