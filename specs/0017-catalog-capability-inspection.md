# DATA-013: inspeção da capacidade de catálogos na Free

Data: 11/12/2026. Base: bbf81915e2cb224b0342fe72465d0bd0828ffade, DATA-012 integrada no [PR #15](https://github.com/Henri-fernandes/banking-data-platform/pull/15); CI push 48912447928 aprovou 97 testes, zero skips.

## Autorização e objetivo

Após aprovar a organização por camada/domínio e nomes em português, o responsável respondeu "avance" ao pedido específico: usar OAuth existente somente para consultar identidade, catálogos, privilégios e armazenamento disponíveis, sem criar ou alterar objetos. Essa autorização não inclui DDL/DML, grants, novos recursos/credenciais, armazenamento externo, instalação ou upgrade. A autonomia Git permanece vigente.

Investigar condições observáveis para preparar os catálogos raw, bronze, silver e gold previstos na [decisão 0001](../docs/decisions/0001-layer-catalog-naming.md). A inspeção não garante que uma criação será aceita pela plataforma. Visibilidade parcial de metadados/privilégios deve ser declarada; não inferir ausência de recurso/permissão por resposta incompleta.

## Plano e critérios

1. Conferir Git, preservar código/dados/ambiente e usar o CLI já existente, gerenciando o OAuth sem extrair tokens. Confirmar perfil/host esperado e identidade ativa; manter identificadores privados somente em memória, sem publicar nomes pessoais, endereços, IDs de metastore ou caminhos de storage.
2. Somente comandos auth describe/current-user me e GETs workspace API: metastore_summary; catalogs com paginação até ausência de next_page_token; catalog workspace; effective-permissions para metastore e workspace, filtrado pelo principal ativo e paginado. Se os nomes alvo já estiverem visíveis, registrar colisão e consultar seus metadados relevantes, sem alterar recursos.
3. Extrair apenas resultados sanitizados: chamadas concluídas/limitadas, quantidade/nomes públicos conhecidos de catálogos, visibilidade dos alvos, tipos/isolation_mode, presença de campos de armazenamento e privilégios efetivamente informados para o principal consultado. Não copiar saídas brutas de identidade/grants/storage.
4. Não iniciar SQL nem consultar dados de tabelas, alterar warehouse, criar catálogo de teste, conceder permissões ou aplicar fallback de arquitetura. Falha de autenticação/permissão é evidência limitada, não autorização de contorno.
5. Salvar evidência local sanitizada e resumo público nesta especificação; atualizar continuidade/arquitetura conforme o alcance observado. Conferir hashes de artifacts/ e .venv, links/UTF-8/LF/escopo e git diff --check. Sem alteração de código/testes, não repetir a suíte local; integrar após CI do head e registrar CI da main no PR.

Aceite: AC-01 identidade/host confirmados sem vazamento; AC-02 metadados e paginação com alcance claro; AC-03 privilégios/armazenamento observados separados de hipóteses; AC-04 nenhuma mutação/SQL/compute ou custo adicional; AC-05 arquivos preservados, evidências e próxima etapa concreta. Autoavaliação do executor, sem revisão independente.

Arquivos previstos: esta especificação, AGENTS, README, docs/architecture.md, atualização de evidência da decisão 0001 e continuidade DATA-012. Código/DDL/testes/contratos/consultas/glossário existentes permanecem inalterados.

## Resultados observados

Inspeção em 11/12/2026, horário de São Paulo; início registrado em 12/12/2026 01:33:31 UTC. Comandos executados por `.\.venv\Scripts\python.exe -B -`, reutilizando o CLI existente por subprocesso, sem instalação. `auth describe` confirmou o host esperado; `current-user me` confirmou identidade ativa. Os GETs principais retornaram 0. Nenhum token foi extraído ou publicado.

| Consulta | Resultado e alcance |
|---|---|
| catalogs, com include_browse=true e paginação completa | Três catálogos visíveis: workspace, samples e system. raw, bronze, silver e gold não foram observados. Isso não prova inexistência de catálogos invisíveis ao principal. |
| catalog workspace | MANAGED_CATALOG, ISOLATED; storage_root e storage_location presentes e não vazios. Caminhos omitidos da evidência; não são autorização nem indicação de local reutilizável para novos catálogos. |
| metastore_summary e metastore completo | Ambos acessíveis; storage_root, storage_root_credential_id e default_storage_root não informados. Campo omitido não prova inexistência de armazenamento nem incompatibilidade com criação por armazenamento padrão. |
| effective-permissions de metastore/workspace, filtro do usuário ativo | Paginação concluída, respectivamente duas e uma atribuições retornadas; seus principals não correspondem ao usuário nem aos nomes dos três grupos informados na identidade. Não foi possível estabelecer CREATE_CATALOG efetivo para esse usuário. |
| effective-permissions, filtro de cada um dos três grupos da identidade | As seis consultas retornaram erro do CLI. Um diagnóstico sanitizado identificou principal não encontrado; não extrapolar essa causa para os demais erros. Não houve concessão, contorno ou consulta a identidades de terceiros. |

O campo local explicit_create_catalog=false significa somente que nenhuma atribuição correspondente foi identificada pelo extrator. Não significa prova de negação. A API retornou atribuições não associáveis à identidade/grupos disponíveis; a interpretação permanece inconclusiva. Também não foi demonstrado que esta conta exige upgrade ou proíbe catálogos adicionais.

Evidências locais ignoradas: artifacts/catalog_capability_inspection.json, catalog_capability_identity_permissions_detail.json, catalog_capability_permissions_interpretation.json e catalog_capability_metastore_storage.json. Contêm somente resumos sanitizados; nomes pessoais, host privado, IDs e caminhos de armazenamento não foram publicados. As consultas adicionais de metastore completo e grupos esclarecem os mesmos metadados autorizados, sem ampliar o escopo para dados de tabelas.

Não houve SQL, DDL/DML, criação/alteração de objetos ou grants, ação sobre warehouse, instalação ou upgrade. Não foi reconfirmado o estado do warehouse nesta inspeção; a confirmação histórica STOPPED permanece na DATA-010. Os lotes existentes e a decisão lógica de nomes permanecem válidos.

## Próxima etapa concreta, ainda não autorizada

Os metadados não bastaram para concluir a viabilidade. Proposta de teste mínimo: criar somente o catálogo raw com armazenamento padrão oferecido pela plataforma, sem schemas de negócio, tabelas ou carga. Usar o OAuth existente especificamente para esse teste; não iniciar warehouse.

1. Consultar GET /api/2.1/unity-catalog/catalogs/raw. Se existir, parar por colisão; erro de autorização ou outro resultado ambíguo também interrompe. Prosseguir somente com ausência explícita.
2. Enviar uma única solicitação POST /api/2.1/unity-catalog/catalogs com o corpo abaixo, sem storage_root, credencial ou localização externa. Não repetir automaticamente após timeout: consultar raw para esclarecer o resultado antes de qualquer nova decisão.

```json
{"name":"raw","comment":"Banking Data Platform: originais e proveniencia; DATA-013"}
```

3. Se a plataforma aceitar, consultar o catálogo e registrar os metadados sanitizados. Conservar o recurso para a camada RAW, sem DROP automático; schemas internos criados pela plataforma podem acompanhar o catálogo. Se exigir storage, privilégio adicional ou upgrade, registrar a recusa e parar. Não copiar o storage_root de workspace nem alterar grants.

Esse teste cria infraestrutura e exige autorização explícita segundo AGENTS.md. Não está incluído no "avance" de inspeção somente leitura. A documentação da API admite criação de catálogo sem storage_root explícito, mas não garante aceitação na nossa Free. Os demais catálogos, schemas e a migração B continuam em etapa posterior; a alternativa workspace com schemas camada/domínio permanece não selecionada.

Referências: [listagem e visibilidade](https://docs.databricks.com/api/uc-catalogs/v1/list-catalogs), [permissões efetivas](https://docs.databricks.com/api/uc-grants/v1/get-effective-permissions), [metastore](https://docs.databricks.com/api/uc-metastores/v1/get-metastore-summary), [criação de catálogo](https://docs.databricks.com/api/uc-catalogs/v1/create-catalog) e [armazenamento padrão](https://docs.databricks.com/aws/en/storage/default-storage), consultadas em 11/12/2026.

Estado: inspeção executada, com capacidade de criação inconclusiva; proposta de teste pronta para autorização. Sem revisão independente. Verificações documentais e publicação registradas abaixo; não confundir CI de código com evidência de capacidade da conta.

## Verificação e encerramento documental

Retomada em 14/12/2026: Git conferido na branch docs/catalog-capability-inspection, base bbf81915e2cb224b0342fe72465d0bd0828ffade. Os seis documentos desta entrega eram as únicas alterações; nenhum PR aberto. Não foram repetidas as consultas de conta de 11/12: são observações datadas, não prova de condições atuais.

`.\.venv\Scripts\python.exe -B -` verificou UTF-8/LF, links locais, escopo, ausência dos padrões privados conhecidos e preservação por SHA-256 dos 34 artefatos anteriores e dos 861 arquivos da .venv. Agregado .venv de17f78ed3c733f1bd8ce361588d6fec3d613bd49ee3850532b222a446bcb9f9, com pares caminho POSIX/hash ordenados lexicograficamente. A primeira comparação usou ordem de Path do Windows e falhou; corrigir somente a ordenação reproduziu o agregado anterior, sem alterar arquivos. Resultado da verificação corrigida: 30 Markdown, 157 links locais, retorno 0; git diff --check aprovado. Evidência local com hashes em artifacts/catalog_capability_doc_verification.json.

Código, SQL, testes, contratos, fixtures e CI sem alterações. Suíte local não repetida para documentação; CI do head atual é requisito de integração, a ser registrado no PR junto ao resultado da main. AC-01 a AC-05 atendidos no alcance de inspeção/documentação, mantendo explícitos os metadados inconclusivos. Autoavaliação do executor, sem revisão independente. Próximo passo permitido sem nova autorização: concluir publicação documental. Criar raw pelo teste descrito acima depende de autorização específica para infraestrutura/OAuth desse teste; não executar migração, carga ou outros catálogos por consequência.

Publicação: [PR #16](https://github.com/Henri-fernandes/banking-data-platform/pull/16), branch docs/catalog-capability-inspection, inspeção e proposta no commit cd4866bbac83af31347a6ff7049378d532673c87. Esta atualização de continuidade não altera os resultados da conta. Integrar somente com CI aprovado no head final; registrar run/SHA do PR e da main integrada no corpo do PR. Preservar branch e histórico. Nenhuma autorização de criação de catálogo foi recebida nesta entrega.

## Extensão autorizada: teste de criação de raw

Em 14/12/2026, após integração do PR #16 em 4f038c73782baa4ce26172a7d13192f4b4780701 (CI push 49313628459: 97 testes, zero skips), o responsável respondeu "avance" à pergunta específica: usar o OAuth existente para tentar criar somente raw, sem tabelas, alterações de permissões ou upgrade. Essa resposta autoriza o teste concreto acima; substitui a pendência de autorização somente para esse catálogo. Os resultados de leitura de 11/12 permanecem históricos.

Execução prevista: conferir host/identidade ativa, consultar raw, exigir ausência explícita antes da única invocação POST com o corpo proposto, e conferir o resultado por GET. Salvar checkpoint sanitizado antes do POST; não repetir automaticamente a criação se a sessão falhar. Recusar colisão e erros ambíguos. Sem SQL, warehouse, grants, credenciais/localização externa, alteração dos objetos existentes ou criação de bronze/silver/gold. Conservar raw se criado, sem DROP. Falha por requisito adicional encerra o teste.

Entrega em docs/raw-catalog-test: resultado nesta especificação; continuidade em AGENTS, README, arquitetura e decisão 0001, sem modificar carregadores, DDL, contratos ou dados. Conferir preservação dos artefatos/ambiente, links/UTF-8/LF/escopo e git diff --check; fluxo Git autônomo com CI do head e da main. Autoavaliação, sem revisão independente. Próximo passo agora autorizado: executar somente esse teste.

### Resultado do teste REST

Em 14/12/2026, 11:52:30 a 11:52:35 de São Paulo (14:52:30 a 14:52:35 UTC), `.\.venv\Scripts\python.exe -B artifacts/raw_catalog_test.py` usou o CLI existente, perfil/host privados conferidos e identidade ativa. Uma consulta GET confirmou ausência explícita de raw. Foi gravado checkpoint antes de uma única invocação POST com o corpo aprovado, sem storage_root. O CLI retornou 1 na criação; o GET posterior retornou ausência explícita de raw. Resultado: criação recusada, catálogo não criado; não houve segunda tentativa.

O classificador local marcou missing_storage=true por encontrar termos de armazenamento na mensagem. Esse nome de campo é apenas uma heurística de texto: não comprova sozinho falta de storage, causa exclusiva ou ausência de permissão. A mensagem bruta não foi preservada; não é possível reproduzir seu texto ou atribuir um código de erro não retornado pelo extrator. Falta de menção a permissão/edição no classificador também não prova capacidade nesses aspectos.

Relatório sanitizado em artifacts/raw_catalog_test_report.json; executor operacional local ignorado em artifacts/raw_catalog_test.py, sem integração ao produto. O processo retornou 0 por concluir o registro do teste, enquanto o POST retornou 1 e o recurso permaneceu ausente. Isso não é criação aprovada nem teste remoto bem-sucedido. Os 41 artefatos anteriores ao relatório (incluindo o executor local) permaneceram idênticos por SHA-256. Nenhum SQL, ação sobre warehouse, grant, credencial nova, localização externa, instalação ou upgrade. Não consultar/parar compute nesta entrega; o estado histórico não foi reconfirmado.

### Continuidade proposta após a recusa

A referência de armazenamento padrão, reconsultada em 14/12/2026, descreve criação pela interface com Use default storage ou por SQL em workspaces serverless. Já a API REST de catálogos descreve herança da raiz do metastore quando storage_root é omitido. A tentativa REST não confirmou esse caminho na nossa conta, nem testou a opção da interface/SQL. Compute serverless existente não prova que a conta seja um workspace serverless com essa capacidade. As limitações públicas da Free não estabelecem nessa página uma proibição geral a novos catálogos. Não declarar que é necessário pagar ou abandonar o desenho por este único resultado.

Opção recomendada para preservar o desenho: teste único pela via SQL documentada, **ainda não autorizado nem executado**. Corpo concreto:

```sql
CREATE CATALOG raw
COMMENT 'Banking Data Platform: originais e proveniencia; DATA-013';
```

Antes dele: conferir novamente host/identidade, ausência explícita de raw por GET e o warehouse Free existente (2X-Small, serverless, estado estável STOPPED ou RUNNING). A execução pode iniciar esse warehouse e consumir a cota Free. Após uma única submissão SQL, acompanhar seu identificador até conclusão e consultar raw por GET; não repetir CREATE depois de timeout. Em erro/resultado pendente, registrar e interromper; cancelar uma declaração ainda pendente antes do encerramento. Se o warehouse estava STOPPED, solicitar parada e confirmar STOPPED; se estava RUNNING, preservar esse estado. Nenhum DROP, tabela, grant, storage externo ou novo compute. Se exigir custo/recurso adicional, parar. Esta opção amplia o escopo para SQL/uso e eventual parada do warehouse e, portanto, requer autorização específica.

Alternativa de organização dentro de workspace, caso o responsável prefira não prosseguir com catálogos: combinar camada/domínio no schema. Exemplo concreto para o mesmo B, **não selecionado nem criado**:

| Destino alternativo | Objeto atual B |
|---|---|
| workspace.raw_ing.artefato | raw_artifact |
| workspace.bronze_cad.cliente | bronze_customer_reference |
| workspace.bronze_ref.uf | bronze_state_reference |
| workspace.silver_ctl.publicacao | dataset_release |
| workspace.silver_cad.cliente_uf | silver_customer_geography |

ing = ingestão; cad = cadastro; ref = referência; ctl = controle. Gold futuro pode usar gold_cred e gold_cad; continua sem produto financeiro modelado. Essa alternativa altera a escolha lógica e precisa de confirmação antes de preparar sua migração. Não é consequência automática da recusa REST. Preservar todas as cargas atuais durante qualquer futura reconciliação.

Estado da extensão: teste REST executado e encerrado por recusa; raw ausente. Próximo passo remoto depende de autorização do teste SQL acima, ou de escolha explícita da alternativa. Fluxo Git documental continua autorizado. Referências reconsultadas: [API de criação](https://docs.databricks.com/api/uc-catalogs/v1/create-catalog), [armazenamento padrão](https://docs.databricks.com/aws/en/storage/default-storage) e [limitações da Free](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).

Verificação da extensão em 14/12/2026: `.\.venv\Scripts\python.exe -B -` conferiu os cinco documentos alterados, UTF-8/LF, 30 Markdown e 157 links locais, escopo, padrões privados conhecidos e git diff --check, retorno 0. Os 41 artefatos protegidos e os 861 arquivos da .venv permaneceram idênticos por SHA-256; agregado do ambiente igual ao registrado anteriormente. Evidência e hashes em artifacts/raw_catalog_test_doc_verification.json. Código/SQL/contratos/fixtures/testes/CI versionados sem diff. Sem nova suíte local por prosa; a integração requer CI do head final e o PR registrará também o run da main. Essas verificações documentais não transformam a criação recusada em sucesso. Autoavaliação, sem revisão independente.

Publicação da extensão: [PR #17](https://github.com/Henri-fernandes/banking-data-platform/pull/17), branch docs/raw-catalog-test, resultado e propostas no commit ca6675d9c20b42ecf234a32c01fafb24eae5b51f. Esta atualização de continuidade não altera o teste. Integrar somente com CI aprovado no head final e registrar run/SHA de PR/main no corpo do PR. Preservar branch/histórico e as evidências anteriores; não repetir POST nem iniciar SQL na sequência desta entrega.

## Extensão autorizada: teste SQL de raw

Em 14/12/2026, após integração do PR #17 em 70580f70b66066eba56166609756037a2ffafc65 (CI push 49315326754: 97 testes, zero skips), o responsável respondeu "sim" ao pedido específico: tentar somente CREATE CATALOG raw pelo SQL, usando o warehouse Free existente e parando-o ao final se estava parado. A resposta autoriza o plano SQL concreto acima, com OAuth existente, acompanhamento/cancelamento da declaração e verificação do estado final do warehouse. Não autoriza outros catálogos, schemas de negócio, tabelas, grants, armazenamento externo, upgrade ou migração. Os resultados REST anteriores permanecem históricos; não repetir aquela requisição de criação.

Executar uma única submissão SQL, com checkpoint antes do envio e identificador de acompanhamento local privado se retornado. Conferir host/identidade, ausência explícita de raw e warehouse 2X-Small/serverless em estado estável; registrar a mensagem de falha sanitizada sem tokens/dados pessoais/storage. Não repetir CREATE depois de timeout. Se houver declaração pendente, solicitar cancelamento; se o warehouse estava STOPPED, solicitar parada e confirmar por GET, com acompanhamento adicional se o prazo inicial expirar. Conferir raw por GET ao final; conservar o catálogo se criado, sem DROP. Git autônomo e verificação documental/CI permanecem autorizados. Registrar resultado e próximo passo nesta seção; autoavaliação, sem revisão independente.

### Resultado SQL e encerramento

Em 14/12/2026, `.\.venv\Scripts\python.exe -B artifacts/raw_catalog_sql_test.py` executou o teste por CLI existente com OAuth pessoal autorizado. Às 12:00:41 de São Paulo (15:00:41 UTC), começou a conferência: host esperado, identidade ativa, raw explicitamente ausente e warehouse existente 2X-Small/serverless inicialmente STOPPED. Uma única submissão de CREATE CATALOG raw retornou identificador e passou de PENDING para SUCCEEDED. Não houve nova submissão nem cancelamento necessário.

GET posterior confirmou raw com o comentário esperado, owner correspondente ao usuário ativo, tipo MANAGED_CATALOG e isolation_mode OPEN. storage_root/storage_location presentes e não vazios; caminhos privados omitidos. Nenhuma localização externa foi enviada. A evidência comprova criar esse catálogo pela via SQL na conta atual, sem demonstrar criação de bronze/silver/gold, aplicação de grants, isolamento entre equipes ou política de acesso. OPEN é o metadado observado; não o apresentar como governança configurada ou testar permissões de outros usuários.

A primeira solicitação REST de parada foi aceita, mas os GETs ainda retornaram RUNNING até o limite local de 120 segundos. O executor terminou às 12:02:53 com criação comprovada e parada ainda não confirmada. Uma solicitação adicional `warehouses stop --no-wait` seguida de GET confirmou STOPPED às 12:03:14 de São Paulo (15:03:14 UTC). Não atribuir causalidade exclusiva à segunda chamada nem confundir aceitação da parada com estado confirmado. Nenhum SQL adicional nessa conferência; o estado inicial foi restaurado.

Evidências locais: artifacts/raw_catalog_sql_test_report.json e raw_catalog_sql_test_cleanup_followup.json, sem credenciais. Identificador da declaração/warehouse somente em checkpoint privado ignorado para recuperação, sem publicar IDs, host, nomes pessoais ou caminhos de storage. O executor retornou 0; o status remoto da única declaração foi SUCCEEDED. Nenhuma tabela/dado de negócio, grant, configuração de compute, dependência, armazenamento externo ou upgrade foi alterado. Sem consulta remota dos lotes anteriores; sua preservação operacional decorre do escopo de comandos, não de nova auditoria das tabelas.

Estado: raw criado e mantido; warehouse STOPPED confirmado. O resultado REST anterior permanece válido para aquela via. O desenho de catálogos por camada continua aceito; a alternativa workspace não foi selecionada. Próximo passo permitido: preparação local do DDL/planejador/carregador conforme a fase 2 da decisão 0001. A [DATA-014](0018-layer-domain-ddl-preparation.md) concretiza o primeiro DDL sem executar schemas, tabelas ou outros catálogos. A autorização deste teste foi consumida; não repetir CREATE raw nem estender para a migração remota.

Referências reconsultadas em 14/12/2026: [execução e status SQL](https://docs.databricks.com/api/statement-execution/v1/execute-statement), [armazenamento padrão](https://docs.databricks.com/aws/en/storage/default-storage) e [parada do warehouse](https://docs.databricks.com/api/warehouses/v1/stop-warehouse). Os resultados acima são da conta, não inferências da documentação pública.

Verificação de encerramento em 14/12/2026: os 45 artefatos anteriores ao relatório SQL e os 861 arquivos da .venv permaneceram idênticos por SHA-256. A conferência conjunta com a DATA-014 verificou sete arquivos UTF-8/LF, 31 Markdown, 163 links locais, escopo, padrões privados conhecidos e git diff --check, retorno 0, usando `.\.venv\Scripts\python.exe -B -`. Evidência local em artifacts/raw_catalog_sql_and_ddl_doc_verification.json. Nenhuma alteração dos carregadores/testes/contratos/fixtures/CI anteriores; DDL novo somente preparado localmente na DATA-014. A suíte local geral não foi repetida: a verificação específica do novo SELECT está na DATA-014; CI do head final continua obrigatório. Autoavaliação, sem revisão independente. Próximo passo local permitido: preparar plano/carregador/testes do layout novo; nenhuma autorização de novos recursos remotos está implícita neste encerramento.

Publicação da extensão SQL junto à DATA-014: [PR #18](https://github.com/Henri-fernandes/banking-data-platform/pull/18), branch docs/raw-catalog-sql-test, evidências no commit 9beb7489136f750cf61c4577ec8750ed8902fafe. O corpo do PR registrará run/SHA do head final e da main integrada. Preservar os resultados anteriores e a branch; não repetir o teste nem iniciar outra execução remota.
