# Desenvolvimento e continuidade

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável, em 02/12/2026; verificação atualizada em 10/12/2026. Bootstrap, verificador e entregas posteriores têm evidências nas respectivas especificações. As condições de autorização têm fonte em [AGENTS.md](../AGENTS.md#condições-operacionais).

## Entrada de uma demanda

1. Receber problema, responsável e resultado esperado. Distinguir requisito aprovado de sugestão.
2. Conferir Git, alterações preexistentes e autorização vigente.
3. Ler a especificação ativa e consultar somente referências necessárias.
4. Registrar escopo permitido, tarefas, arquivos e critérios de aceitação.
5. Apresentar decisões antes de executar a implementação correspondente.
6. Executar, verificar, revisar e registrar evidências compatíveis com a entrega.
7. Encerrar com handoff e próxima ação permitida.

Uma implementação prevista no roadmap exige sua própria autorização. O processo pode ser curto para mudanças pequenas, mas deve manter escopo, verificação e evidência.

## Autoridade e orçamento de contexto

| Informação | Fonte e tratamento |
|---|---|
| Limites operacionais permanentes | AGENTS.md |
| Responsabilidades e alternativas técnicas | docs/architecture.md |
| Objetivo, arquivos e critérios da demanda | Especificação ativa em specs/ |
| Resultados observados | Evidência datada, vinculada aos arquivos verificados |
| Particularidades privadas e temporárias | .local/, sem requisito de disponibilidade para outros autores |
| Hipótese | Identificação explícita e condição de confirmação ou descarte |

AGENTS.md deve conter caminhos de consulta com gatilhos claros, sem incorporar o histórico. Meta inicial de autoria: até 1.000 tokens para instruções permanentes do projeto; não é limite comprovado de ferramenta. A medição exata depende de informação do harness ou tokenizer identificado.

Registrar arquivos/seções consultados e bytes quando útil; tokens e custo somente quando observáveis. Caracteres não equivalem a tokens exatos. Ler por seção quando uma referência crescer; dividir documentos quando misturarem responsabilidades.

Uma referência técnica deve indicar autoridade, fonte, data e motivo de revisão. Ao encontrar contradição, registrar os trechos e sua origem. Divergência financeira retorna ao responsável; uma inferência do agente não se torna requisito aprovado.

## Especificações e evidências

Cada demanda relevante tem um Markdown em specs/. O registro contém problema, objetivo, proposta, escopo, exclusões, impacto, arquitetura, alternativas, decisões, riscos, tarefas, dependências, arquivos, critérios, comandos, descobertas, evidências, handoff e resultado. A [primeira especificação](../specs/0001-foundation.md) é o exemplo inicial; um template separado só será criado quando houver repetição.

Cada tarefa identifica objetivo, entradas, arquivos permitidos, saídas, dependências, critério de conclusão, verificações previstas e autorizações necessárias. Depois da execução, registra resultados e referência ao commit, se autorizado.

Estados são conclusões sustentadas por fatos:

| Estado | Evidência mínima |
|---|---|
| Especificada | Escopo e critérios revisados |
| Implementada | Artefatos identificados existem |
| Verificada | Comandos e resultados correspondem à versão dos artefatos |
| Revisada | Observações independentes tratadas ou aceitas pelo responsável |
| Commitada | Autorização específica e SHA do commit |
| Publicada | Autorização de envio, destino e revisão efetivamente disponível |

Campos de acompanhamento são resumos; não substituem as evidências. Começar com conferência manual. Parser, banco de acompanhamento e CLI dependem de necessidade recorrente demonstrada.

Uma evidência registra data, ambiente, comando, resultado, saída necessária, versão e limitações. Antes do primeiro commit, hashes dos arquivos podem identificar o conteúdo. Depois, usar também SHA e mudanças locais relevantes. Sanitizar caminhos pessoais e informações sensíveis; preservar resultados suficientes para avaliar o alcance da conclusão.

## Verificação e revisão

| Gate | Comportamento a demonstrar quando aplicável |
|---|---|
| Escopo | Apenas arquivos e ações aprovados; trabalho preexistente preservado |
| Contrato | Tipos, nulabilidade, chaves, grão e versões coerentes |
| Comportamento | Entradas válidas e falhas relevantes exercitadas |
| Idempotência | Reexecução do lote não duplica resultado publicado |
| Revisões | Entrada corrigida permanece rastreável e atualiza o recorte correto |
| Publicação | Falha de validação impede disponibilizar saída inconsistente |
| Revisão independente | Avaliação por pessoa ou agente distinto sobre conteúdo identificado |
| Git | Conteúdo e destino revisados antes das ações autorizadas |

Escolher testes pelo risco. Documentação terá revisão de conteúdo, links, escopo e preservação de arquivos; não exige testes que apenas reproduzam a prosa. Código futuro poderá ter testes unitários, de contrato e integração, com regressão, concorrência e reconciliação quando pertinentes.

CI deve reutilizar a mesma verificação local, sem permissões extras por conveniência. A [FND-003](../specs/0003-verification-ci.md) registra o verificador comprovado localmente e a execução bem-sucedida do workflow Windows no PR #2. Hooks locais são contornáveis; CI não impede commit local. Proteção remota, sandbox e separação de permissões exigem configuração e teste próprios. AGENTS.md, Git worktree e um wrapper de comandos não substituem esses controles.

## Isolamento e papéis

Começar com um executor sequencial. Após existir commit-base autorizado, demandas com necessidade de isolamento podem usar branch, worktree, ambiente virtual e diretório de saída próprios. Validar caminhos no Windows e evitar colisões de arquivos. Worktrees compartilham recursos do repositório e permissões do usuário; não isolam credenciais ou rede.

| Papel conceitual | Responsabilidade |
|---|---|
| Architect | Avaliar interfaces, responsabilidades e alternativas |
| Scout | Investigar e retornar fontes/evidências compactas |
| Planner | Estruturar critérios, tarefas e dependências |
| Runner | Implementar o escopo autorizado |
| Verifier | Executar verificações e conferir resultados |
| Reviewer | Procurar falhas, riscos e regressões |
| Orchestrator | Coordenar trabalho com dependências ou paralelismo real |

Esses papéis não exigem sete processos. Delegar somente quando o benefício superar contexto, custo e coordenação. Cada delegação delimita entradas, arquivos, ferramentas, orçamento, critérios e retorno. Escritas concorrentes no mesmo escopo exigem coordenação; um executor não certifica sozinho sua própria revisão independente.

## Skills e interoperabilidade

Fonte: .agents/skills/. Os dois procedimentos abaixo foram escritos a partir das rotinas exercitadas de especificação e verificação. Não importar todo o acervo pessoal para o repositório.

A [FND-004](../specs/0004-project-skills.md) registra os critérios de descoberta e os ensaios de uso. Os dois SKILL.md foram criados e passaram na conferência de formato mínimo e referências. Em 10/12/2026, o catálogo recebido pelo agente incluiu os dois nomes, descrições e caminhos locais; isso comprovou descoberta na conversa atual. As duas skills foram carregadas e usadas de forma assistida, por continuação contextual autorizada: revisão dos critérios existentes e verificação documental/local. O comando local descobriu 19 testes, com 18 aprovados e um skipped por WinError 1314. Isso não equivale aos ensaios com menções literais nem prova seleção automática nos cenários restantes. Nenhum instalador, pacote adicional ou configuração global foi usado.

| Procedimento | Pré-requisito, procedimento e conclusão |
|---|---|
| [bdp-spec](../.agents/skills/bdp-spec/SKILL.md) | Demanda recebida; estruturar critérios e limites; concluir sem inventar requisitos financeiros |
| [bdp-verify](../.agents/skills/bdp-verify/SKILL.md) | Especificação e verificações autorizadas; executar e registrar; concluir com resultados e limitações |
| bdp-contract, intermediária | Contrato existente; avaliar mudança; concluir com compatibilidade e testes |

A descrição determina quando carregar; o corpo informa passos e critérios. Referências ficam junto ao procedimento ou apontam para a fonte técnica. Configurações de ferramenta são específicas do harness e precisam de testes negativos.

| Superfície | Consequência para adoção |
|---|---|
| Codex | Documenta AGENTS.md e .agents/skills; testar descoberta na superfície usada |
| Claude CLI instalado | Versão observada 2.1.238 antecede suporte direto a AGENTS.md; se utilizado, propor CLAUDE.md com @AGENTS.md |
| Claude no VS Code | Versão diferente da CLI; carregamento ainda não comprovado neste projeto |
| Copilot | Suporte varia entre IDE, CLI, revisão e agente em nuvem; selecionar superfície antes do adaptador |
| OpenCode | Documenta AGENTS.md e .agents/skills; ferramenta não verificada localmente |

Uma cópia de skill para .claude/skills, quando necessária, terá origem identificada e verificação de divergência. Evitar symlinks como requisito no Windows. Não gerar adaptadores para ferramentas sem uso real.

Para um ensaio explícito, a interface deve disponibilizar a skill para menção/seleção. Na CLI ou extensão IDE do Codex, o [guia de skills](https://learn.chatgpt.com/docs/build-skills), consultado em 09/12/2026, descreve menções com `$` ou /skills; no ChatGPT desktop, Skills na barra lateral e menções com `@`. A superfície e o resultado efetivamente observados precisam ser registrados na FND-004. O catálogo fornecido ao agente foi observado; a presença desses controles na interface visual do responsável não foi inferida desse catálogo.

As fontes oficiais consultadas em 02/12/2026 são [Codex: instruções](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Codex: skills](https://learn.chatgpt.com/docs/build-skills), [Claude: memória](https://code.claude.com/docs/en/memory), [Claude: skills](https://code.claude.com/docs/en/skills), [Copilot: instruções](https://docs.github.com/en/copilot/reference/custom-instructions-support) e [OpenCode: skills](https://opencode.ai/docs/skills/). A documentação atual não comprova o comportamento de toda versão instalada.

Hooks têm escopos e formatos próprios: [Codex](https://learn.chatgpt.com/docs/config-file/config-advanced#hooks) e [Claude](https://code.claude.com/docs/en/hooks). Testar evento, entrada, decisão e falha antes de contabilizar um bloqueio. No Claude, allowed-tools de skill concede permissões, não constitui uma lista exclusiva de ferramentas disponíveis.

## Bootstrap local

O [bootstrap FND-002](../specs/0002-local-bootstrap.md) usa o Python disponível e a biblioteca padrão, sem instalar dependências. A versão exigida está em [pyproject.toml](../pyproject.toml); scripts/bootstrap.py aceita somente CPython final e a restrição exata ==X.Y.Z. O script deriva a raiz da sua própria localização e sempre usa .venv nesse checkout.

Comandos a partir da raiz no Windows:

```powershell
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
.\.venv\Scripts\python.exe -B scripts/bootstrap.py create
.\.venv\Scripts\python.exe -B scripts/verify.py
```

check apenas confere. create cria somente quando o destino está ausente; se ele existir e for válido, reutiliza sem alterar arquivos. Um destino incompatível, incompleto, arquivo, link ou junction é recusado. Falha durante criação pode deixar um destino parcial; o script não o apaga ou repara automaticamente. Execute create com um único executor por checkout.

Em checkout novo sem .venv, use `py -3.12 -B scripts/bootstrap.py create` com um CPython compatível já instalado. O launcher não garante o patch; o bootstrap recusa versão diferente da configuração e não baixa outro interpretador. Um ambiente novo é criado sem pip; o pip existente no ambiente do autor foi preservado. Não mover ou copiar .venv entre projetos ou worktrees.

O processo retorna 0 em sucesso, 1 em falha operacional/configuração e 2 em uso incorreto. A inspeção usa subprocesso sem shell, com -I -B e timeout de 15 segundos. Isso confere condições de um ambiente de desenvolvimento confiável; não comprova integridade de binários ou isolamento de segurança.

A suíte usa diretórios temporários para criação e falhas. O teste de symlink real pode ser skipped por restrições do Windows; junction e falhas de probe/criação têm cenários simulados, identificados na [evidência da execução](../specs/0002-local-bootstrap.md#evidências-da-implementação). Não interpretar simulação como validação operacional do recurso.

scripts/verify.py é a entrada recomendada de verificação. Exige ser chamado pelo Python da .venv deste checkout, reutiliza bootstrap check e descobre test_*.py sob tests/, independentemente do diretório corrente. Retorna 1 para ambiente inválido, erro de descoberta/importação, falha de teste, zero testes ou todos os casos descobertos ignorados; argumentos não suportados retornam 2. Sucesso retorna 0. O resumo informa discovered, executed (testsRun do unittest, incluindo skips individuais) e skipped (também inclui skips de fixtures e subtestes). Um skip em setUpClass não conta como teste executado; outros testes aprovados ainda permitem sucesso. A decisão de aprovação desconta apenas skips dos casos originais descobertos; um subteste ignorado não equivale a ignorar o método inteiro. Os nove testes do verificador usam suítes temporárias controladas e subprocessos reais, sem invocar a suíte real recursivamente.

O workflow .github/workflows/verify.yml usa um runner padrão windows-2025 para pull_request destinado à main, push na main e disparo manual. O job exige repositório público, tem contents: read, timeout de dez minutos e cancela execuções substituídas do mesmo PR/ref. Checkout e setup-python são fixados por SHA; a versão Python vem do pyproject.toml. Não há cache de pacotes, upload de artefatos ou segredos do projeto. As execuções autorizadas do PR #2 e do merge a457005 na main selecionaram CPython 3.12.10 e aprovaram os 19 testes, inclusive symlink real, sem skips. No PR, checkout executou o merge de teste do GitHub; no evento push, o run identificou o merge integrado na main. SHAs e URLs estão na especificação. workflow_dispatch ainda não foi exercitado. Um job ignorado não comprova qualidade; o workflow não configura proteção de branch.

## Organização e evolução

O [primeiro lote cadastral](../specs/0005-customer-fixture-tables.md) é executado com `.\.venv\Scripts\python.exe -B scripts/customer_fixture.py`. O destino padrão é artifacts/customer_fixture.sqlite3; a última linha da saída é um resumo JSON, precedido da conferência do ambiente. Retorno 0 significa artefato publicado/reutilizado, 1 significa rejeição ou erro, e 2 uso inválido da CLI. --input, --database e --reference-date permitem ensaios locais; os padrões são derivados do checkout. Um banco existente de outra aplicação é recusado e não há opção de reset destrutivo.

O CSV tem exatamente customer_id, customer_type e state_code. As regras são de formato do fixture: DEMO-NNN, PF/PJ e duas letras maiúsculas; não validam cadastro real ou catálogo oficial de UFs. A referência 2026-01-31 é da amostra técnica. O hash identifica bytes originais, sem normalização; fonte/data/hash determinam o artefato. Revisões são preservadas e a view escolhe a maior revisão publicada. Repetir uma revisão antiga não reverte a view. Falhas de qualidade ficam em RAW com motivo; falha SQL durante publicação reverte a transação inteira. Um artefato rejeitado repetido continua rejeitado; alteração do contrato de validação exigirá evolução própria.

SQLite usa FK/constraints locais e serialização por BEGIN IMMEDIATE. Isso não prova concorrência distribuída, grants ou RLS. A [DATA-002](../specs/0006-databricks-customer-fixture.md) materializa o lote em Delta no schema bdp_fixture do catálogo atual. O carregador remoto confere explicitamente unicidade e vínculos por comparação integral dos conjuntos; não estabelece grants nem presume enforcement de chaves. Nenhum produto depende do arquivo privado .local/.

scripts/databricks_customer_fixture.py exige o snapshot completo da DATA-001, o CLI oficial existente e --profile, --host e --warehouse explícitos. --cli aceita um executável de runtime; nenhum caminho de outra aplicação é dependência do produto. O perfil deve descrever exatamente o host autorizado e uma identidade ativa. Apenas o warehouse existente serverless 2X-Small é aceito. Credenciais ficam sob responsabilidade do CLI; o script não recupera nem exibe tokens. Falhas de subprocesso omitem sua saída bruta.

O protocolo faz inspeção dos objetos, confere marcador de versão, tipos, nulabilidade e view, usa parâmetros nomeados e MERGE por identidade, reconcilia os dados, publica e repete. A comparação inclui os bytes RAW após decodificar Base64 MIME; remover quebras da representação não normaliza os bytes de origem. A API retorna até 50 linhas/20.000 bytes; truncamento ou múltiplos chunks são recusados. O prazo por statement é 120 segundos, além do limite de cada subprocesso de 45 segundos; ao vencer o prazo de polling, o cancelamento do statement conhecido é solicitado. Falha de transporte durante a submissão pode impedir obter seu ID; não há retry cego nem garantia de cancelamento nesse caso.

Ao encerrar, a rotina usa o comando nativo warehouses stop e confere STOPPED em até 60 segundos, apenas se encontrou o warehouse inicialmente parado. Um warehouse já RUNNING é preservado. Falha de parada retorna erro; não significa que o compute foi desligado. Nenhuma configuração de tamanho, auto-stop ou plano é alterada. O relatório sanitizado de sucesso fica em artifacts/databricks_customer_fixture_report.json. Execute com um único escritor neste schema; não há proteção distribuída contra escritas externas.

O [contrato DATA-003](../specs/0007-customer-contract-quality.md) está em metadata/customer_reference.v1.json. scripts/customer_contract.py aceita o formato restrito desta versão: campos string não nulos, validação por expressão regular ou lista de valores, chave de um campo e rejeição integral do artefato. O caminho é interno ao checkout, sem seleção de contratos externos por CLI. Mudar a semântica exige versão/migração explícita; editar o contrato v1 não é migração automática de dados já publicados. .gitattributes fixa JSON em LF para estabilizar o hash entre checkouts.

O resumo local acrescenta quality com contract_id, contract_version, contract_sha256, status, received_rows, published_rows, rejected_rows e reason. O SHA-256 identifica os bytes do contrato carregado no processo. received_rows conta os registros após o cabeçalho quando o CSV pode ser lido; erro estrutural/decodificação produz null. rejected_rows conta todos os recebidos de um artefato rejeitado. published_rows é o total associado ao artefato em Bronze, inclusive em replay; não é a quantidade inserida naquela tentativa.

Após ingest/replay, a CLI grava o resumo completo em database.with_suffix('.quality.json'), usando arquivo temporário no mesmo diretório e substituição por rename. A pasta é criada quando necessária. Falha de substituição preserva o relatório anterior e limpa o temporário; não é garantia contra falha física do disco. Falha SQL não gera relatório novo. Falha na escrita posterior ao commit retorna 1 e não desfaz a transação já concluída; reexecutar o mesmo artefato recupera o relatório sem duplicar dados. Cada arquivo representa a última carga concluída/rejeitada daquela CLI, não um histórico de todas as tentativas operacionais.

O relatório Databricks usa a mesma gravação e recebe quality.artifacts e quality.totals após as duas passagens reconciliadas. Os totais contam as duas revisões históricas: oito recebidos, seis publicados e dois rejeitados; clientes atuais continuam três. A DATA-003 conferiu o snapshot local sem modificá-lo e testou a ligação ao relatório remoto com Client/publicação simulados. Não autenticou, ligou compute ou produziu novo relatório de execução real na conta; a evidência real continua sendo a DATA-002.

Ao alterar contrato, carregadores, fixtures, DDL local ou testes, execute scripts/verify.py com o Python do projeto. Os testes usam bancos temporários reais, incluindo falha SQL induzida por trigger; transporte remoto, publicação remota e falhas de escrita têm casos simulados identificados. A pasta artifacts/ é saída reproduzível local, não deve ser enviada ao Git.

### Piloto local de clientes e UFs

scripts/customer_geography.py é a entrada da [DATA-005](../specs/0009-local-customer-geography.md). Reutiliza customer_contract.py e os CSV existentes, além dos contratos ibge_states.v1.json e customer_geography.v1.json. A fonte pública tem URL fixa. A captura usa timeout de socket de vinte segundos e limite de 256 KiB no corpo e após descompressão gzip; o timeout não representa um deadline total independente para uma resposta que envia bytes continuamente. UTF-8, tipos, unicidade, 27 UFs e cinco regiões são conferidos conforme o contrato desta versão; mudança inesperada pede revisão do contrato, não normalização silenciosa.

RAW armazena os bytes JSON depois de decodificar somente Content-Encoding HTTP, sem reserialização do JSON. O manifesto local mantém URL, encoding, captura UTC, SHA-256 e corpo em Base64; isso permite replay, mas não é assinatura de autenticidade de um arquivo editado fora do processo. A ausência do cache gera captura; --refresh-states refaz a consulta pública e só substitui o cache após validação. Cache incompatível/corrompido não é apagado ou sobrescrito automaticamente: use outro caminho para nova captura. HTTP falho não vira artefato vazio; JSON de UF completo, mas inválido, fica rejeitado em RAW sem atualizar o cache válido.

O banco usa application_id, versão e definição exata de objetos conferida contra sql/local/002_customer_geography.sql; não abre/migra o banco do fixture antigo. FK ON e BEGIN IMMEDIATE protegem cada gravação local. Ingestões RAW/Bronze são commitadas antes do release; reconciliação compara bytes, metadados e linhas completas. O release compara também a saída Silver completa, não só a contagem. Correções acrescentam revisão; replay de um par antigo não avança a revisão atual, e um par novo com cadastro obsoleto é recusado. As garantias são de um executor local, sem RLS ou proteção contra alterações externas feitas pelo proprietário do arquivo.

O CSV chamado v2 pode ser o primeiro artefato nesse banco novo: sua revisão local começa em 1, sem alterar os IDs por fonte/referência/hash ou os contadores do banco antigo. Releases guardam IDs fixados e hashes dos três contratos; uma referência UF nova não muda um release antigo. A view contém todo o histórico; filtre release_id ou a maior revisão por reference_date para consultar o recorte atual.

O relatório .quality.json mantém customer_quality com o significado Bronze existente e publication com silver_candidate_rows, silver_published_rows, silver_withheld_rows e motivo. Em recusa, latest_release/current_customers continuam apontando para a publicação válida anterior. Falha operacional não substitui o relatório anterior; falha na escrita posterior aos commits retorna erro e não reverte dados já gravados. Banco, cache, entrada cadastral e relatório não podem compartilhar caminho. Um relatório existente sem o identificador deste piloto é recusado.

Os quinze testes do piloto usam catálogo de UFs sintético, bancos temporários reais e subprocesso offline. HTTP/gzip e indisponibilidade de captura usam simulação; a gravação atômica também possui cobertura compartilhada nos testes anteriores de customer_contract. Triggers reais induzem falhas de publicação, e os cenários de integridade alteram temporariamente metadados/linhas em bancos de teste. A captura real IBGE e o replay com urlopen bloqueado foram executados fora da suíte e estão registrados na especificação. O CI não consulta IBGE nem Databricks.

### Lote B de 300 clientes

scripts/customer_geography_scale.py executa a [DATA-006](../specs/0010-local-customer-geography-scale.md) com metadata/customer_geography_scale.v1.json. Preserva as três sementes do CSV v2, conferidas por SHA-256. DEMO-004 a DEMO-300 alternam PF/PJ pelo número do ID e percorrem as UFs por state_id em ciclo. Os 297 registros adicionais percorrem as 27 UFs onze vezes. CSV em UTF-8/LF é gerado em memória, validado pelo contrato cadastral e preservado em RAW; seus bytes são idênticos nas três referências, mas a referência participa da identidade de cada artefato.

O cache UF é obrigatório, com checksum/estrutura verificados antes de abrir o banco. O lote B não possui captura, atualização automática, flags de volume/período ou conexão remota. Reutiliza ingest, publish e DDL da DATA-005, sem modificar o lote A. O destino é recusado se contiver artefatos/releases fora do conjunto esperado ou FKs inválidas; caminhos protegidos e relatório de outra aplicação também são recusados. A mesma captura deve ser usada nas retomadas; mudar a captura exige outro destino para esta simulação fechada.

O relatório registra versão/hash da configuração, hash do código gerador, da semente e do CSV, IDs da referência e contagens globais. O manifesto do release permanece sendo o dos contratos cadastral/UF/relacionamento; a proveniência do produtor é adicional ao relatório, sem redefinir a identidade dos dados. Falha ao gerar/salvar o relatório depois dos commits não desfaz referências concluídas. Em erro, o relatório anterior não é substituído e o lote pode estar parcial: reexecute com o mesmo snapshot para concluir, sem apagar o banco. Uma falha real induzida por trigger em fevereiro conservou janeiro e foi recuperada na reexecução.

O resultado completo exige quatro artefatos RAW, 27 UFs, 900 registros Bronze e Silver, três releases, 300 clientes distintos e 300 por referência; integridade/FKs são conferidas ao final. Os sete testes novos usam catálogo sintético e bancos/subprocessos reais, incluindo retomada após falha SQL e recusa de arquivos incompatíveis. A demonstração com o snapshot público já capturado usa rede bloqueada e está registrada na DATA-006. Não representa prova de capacidade distribuída ou atualização no Databricks.

### Preparação Databricks do lote A

scripts/databricks_customer_geography.py implementa a [DATA-007](../specs/0011-databricks-geography-preparation.md). O padrão gera um plano, sem instanciar Client ou invocar CLI/autenticação. O SQLite é aberto com mode=ro, e schema, integridade, contratos, dois RAW, 27 UFs, CSV v2 de três clientes, release e Silver são conferidos. O lote B, revisões adicionais e conteúdo divergente são recusados antes da autenticação. O snapshot local precisa estar completo e corresponder aos contratos atuais.

O plano é reconstruído a partir de SQLite/SQL versionados; não existe entrada de plano externo para execução. Catalog é um identificador simples (padrão workspace), schema é bdp_customer_pilot. Há seis DDLs (schema, quatro tabelas e view), cinco MERGEs de estágio (UF em blocos de dez), uma promoção RAW e um MERGE de release. Parâmetros usam o helper já testado do fixture. O plano possui expected com o conteúdo exato e plan_sha256, incluindo hashes de código/DDL. Plano e relatório não podem compartilhar caminho com snapshot/código/DDL; saída de outra aplicação é recusada.

Somente após autorização de OAuth/novos objetos, uma execução seria chamada com valores reais no lugar dos exemplos:

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_customer_geography.py --execute --catalog workspace --cli 'C:\caminho\databricks.exe' --profile BANKING_DATA_PLATFORM --host 'https://<workspace>.cloud.databricks.com' --warehouse '<warehouse-id>' --expected-plan-sha256 '<sha-do-plano-revisado>'
```

--database, --plan-output e --report-output aceitam arquivos próprios. --execute exige argumentos explícitos; hash divergente impede construir o cliente. A presença de --execute/um hash não é prova de aprovação humana nem sandbox. O perfil/host/warehouse existente são validados pelo Client da DATA-002; o namespace novo também confere formato Delta, marcador, colunas/nulabilidade e view antes de reutilizar objetos. Não alterar ou apagar objeto incompatível automaticamente.

Antes de modificar dados, tabelas existentes devem ser subconjuntos exatos da coorte, sem duplicatas. Release já existente exige fontes completas/publicadas e Silver coerente; não há reparo silencioso de publicação divergente. RAW pending e Bronze são inseridos por MERGE, então conferidos integralmente; RAW é promovida e reconferida antes de inserir release. Após release, a Silver inteira é comparada. O replay repete essas verificações. Sem transação entre tabelas, execução concorrente ou rollback remoto automático; dados parciais anteriores ao release podem ser retomados sob o mesmo plano.

Limites/cancelamento são os do Client compartilhado: até 50 linhas/20.000 bytes por resultado, prazo de polling de 120 segundos e subprocesso de 45 segundos; truncamento é erro. Falha de transporte sem statement_id pode impedir cancelamento. A rotina tenta parar somente warehouse inicialmente STOPPED; falha de limpeza retorna erro e não escreve relatório de sucesso. Um warehouse encontrado RUNNING é preservado. Relatório remoto é separado do plano e só é gravado após duas passagens bem-sucedidas; falha ao gravá-lo não desfaz dados já publicados.

Doze testes novos usam SQLite temporário real e um modelo de transporte/metadata/MERGE, sem executar Spark SQL. Exercitam etapas e falhas, não permissões, semântica real do motor ou limites de serviço. A preparação do plano com o lote A real foi executada com Client bloqueado. A execução real posterior está na DATA-008; ela não transforma os cenários simulados de falha em prova remota.

### Execução autorizada do lote A no Databricks

A [DATA-008](../specs/0012-databricks-geography-execution.md) executou o plano f7c73151abf5c36a7cf58953ab03513103160ef6dfa109fd5260d8574ef927c4 sem alterar código/DDL/testes da DATA-007. O CLI existente gerenciou o OAuth pessoal, sem extração de tokens. Preflight validou identidade ativa, host esperado e warehouse serverless 2X-Small. A primeira consulta de metadados retornou zero objetos no alvo. As 65 instruções SQL concluíram o preparo, a carga e o replay: dois RAW, 27 UFs, três clientes, um release e três linhas Silver em ambas as passagens, com reconciliação integral.

artifacts/databricks_customer_geography_report.json contém o resultado e statement_ids, sem credenciais; o registro de execução e a releitura dos resultados ficam em arquivos locais ignorados, identificados na especificação. Depois da execução, GET dos resultados da primeira/última instrução confirmou namespace inicial vazio e Silver exata, sem nova consulta SQL. Um GET do warehouse confirmou STOPPED após a rotina de encerramento; ele já estava STOPPED antes. Não houve instalação, upgrade ou alteração de grants. Lote B e bdp_fixture não foram alvos de SQL nesta execução.

O fluxo normal e o replay do lote A estão comprovados no motor real. Interrupção/retomada desse protocolo, concorrência, RLS, identidade de serviço e carga do lote B não foram executados remotamente. A suíte de CI continua usando simulações e não acessa a conta Databricks. Não reutilizar os argumentos privados da execução como requisito do produto ou dependência pública.

### Preparação Databricks do lote B

A [DATA-009](../specs/0013-databricks-scale-preparation.md) acrescenta --cohort scale ao carregador existente. Pilot permanece o padrão, com os mesmos dados/SQL do plano A anterior; hashes de planos incorporam o código e mudam com esta versão. A prova remota da DATA-008 continua histórica, sem executar automaticamente o código novo na conta.

Scale usa o SQLite artifacts/customer_geography_scale_pilot.sqlite3 e os arquivos databricks_customer_geography_scale_plan.json/databricks_customer_geography_scale_report.json em artifacts/. Abre somente leitura e compara a coorte integral com uma reconstrução SQLite em memória: schema/application_id/versão, integridade/FKs, quatro artefatos e seus bytes, 27 UFs, 900 cadastros, três releases e 900 linhas Silver. Horários de captura/publicação do snapshot são validados e preservados; a reconstrução não precisa produzir os mesmos horários de execução. O plano inclui a proveniência versionada do gerador.

O schema é bdp_customer_scale, uma escolha interna fixa, sem --schema arbitrário. O mesmo DDL é renderizado para esse namespace. Há seis DDLs, 97 MERGEs de estágio (RAW uma linha, UF/cliente dez), uma promoção dos quatro RAW e um MERGE com os três releases. Fontes completas/publicadas são conferidas antes de release; conjuntos de releases parciais/divergentes são recusados. O replay completo retorna depois de reconciliar, sem novas gravações, também para o A.

As leituras B ordenam todas as colunas e paginam com LIMIT/OFFSET interno: 25 linhas, RAW uma linha. Página excessiva, cardinalidade acima do esperado, divergência ou duplicatas bloqueiam publicação. A comparação continua integral como multiconjunto. O Client mantém 50 linhas/20.000 bytes por resultado e recusa truncamento. OFFSET reprocessa linhas ignoradas e não oferece isolamento entre páginas; esse recorte é demonstração de 900 linhas, sem alegar eficiência para grandes volumes. A leitura de um plano B existente aceita no máximo 2 MiB; o limite maior é somente desse arquivo local de saída. Cache público, outros JSON e transporte mantêm seus limites anteriores.

Nove testes novos usam SQLite real para snapshot/reconstrução e ORDER BY/LIMIT/OFFSET; metadados, MERGE e falhas remotas usam transporte simulado, sem Spark SQL. A preparação real repetida bloqueou Client/urlopen/socket e preservou arquivos anteriores. Não atribuir a ela cota, permissões ou execução B comprovadas na conta. Modo remoto futuro exige --cohort scale junto dos argumentos explícitos de execução e do hash revisado, após autorização específica de OAuth/novos objetos.

### Execução autorizada do lote B no Databricks

A [DATA-010](../specs/0014-databricks-scale-execution.md) registra a execução do plano B 51ea7927d97fdfd4e949cae88bc8418d5e613dcc4dc82da7041374c4f82aa6f7 sobre o código integrado da DATA-009. O responsável autorizou explicitamente OAuth pessoal, quatro tabelas Delta e uma view no namespace B, pelo warehouse Free existente. Credenciais são gerenciadas pelo CLI, sem copiar tokens ou publicar argumentos privados.

O relatório operacional usa artifacts/databricks_customer_geography_scale_report.json, separado dos arquivos do A e do plano B. A observação da execução registra etapas, contagens por operação, leituras Silver completas, referências/clientes distintos, identidade do conteúdo e estado inicial/final do warehouse. Não é um transporte simulado: o wrapper observa o Client real e mantém SQL/parâmetros/reconciliação preparados. Os arquivos locais ignorados e seus hashes são identificados na especificação.

A sessão inicial ficou sem relatório final após a primeira Silver completa. O checkpoint registra pelo menos 300 instruções bem-sucedidas, 98 MERGEs e uma promoção; IDs completos dessa tentativa não foram preservados. A retomada validou os objetos existentes com prepare e executou reconcile(complete=True): 103 instruções (93 SELECT, quatro SHOW e seis CREATE IF NOT EXISTS), sem MERGE/UPDATE, todas rastreadas no relatório como recovery_only. A Silver manteve 900 linhas, 300 clientes distintos, 300 por referência e o mesmo hash de conteúdo. Não confundir essa retomada de reconciliação com recuperação real de publicação parcial.

A rotina de limpeza da retomada retornou TimeoutError após 60 segundos e o warehouse continuava RUNNING; a recuperação teve código 1 por esse motivo. Uma nova solicitação direta à API de parada confirmou STOPPED, mantendo 2X-Small/serverless. A finalização posterior teve código 0 e salvou o relatório, preservando a evidência da falha inicial. A causa dessa primeira parada sem confirmação não foi isolada; não foram alterados timeout, transporte ou compute por inferência.

Após a parada, 37 GETs dos resultados já produzidos recuperaram as 900 linhas Silver (incluindo a última página vazia) para arquivo local e nova comparação integral. Não houve nova instrução SQL ou reinício do warehouse; GET posterior confirmou STOPPED. Falha/interrupção antes da publicação, concorrência, RLS e identidade de serviço continuam sem prova real no B. A suíte de CI não usa a conta Databricks.

Avaliar uv quando houver necessidade demonstrada; não criar uv.lock sem adotar a ferramenta. Build de pacote e lock entram quando existirem consumidores e dependências reais.

| Componente | Estado ou condição de introdução |
|---|---|
| src/banking_data/ | Planejado para o primeiro pacote de aplicação |
| tests/test_bootstrap.py | Implementado; verifica comportamento do bootstrap |
| tests/test_verify.py | Implementado; verifica sucesso, falhas, descoberta e skips do verificador |
| pyproject.toml | Implementado; configuração consumida pelo bootstrap |
| Build de pacote e lock | Primeiro pacote instalável e dependências escolhidas; reprodução da instalação verificada |
| .vscode/ | Configuração compartilhada necessária, sem caminhos pessoais |
| .github/workflows/verify.yml | Executado com sucesso no PR #2 e na main após o merge a457005 |
| metadata/customer_reference.v1.json | Implementado: regras cadastrais compartilhadas e schema conferido nos carregadores; sem contrato financeiro |
| scripts/bootstrap.py | Implementado; entrada CLI para conferir/criar ambiente |
| scripts/verify.py | Implementado; verificação do ambiente e suíte completa comprovada no Windows |
| infra/ | Primeiro recurso declarativo autorizado |
| SQL e orquestração | Primeiro pipeline; localização definida junto à implementação |
| docs/decisions/ | Primeira decisão duradoura com alternativas e trade-offs relevantes |

CLI e MCP futuros deverão usar a mesma implementação interna. No primeiro exercício de dados, propor fixture técnico sem significado financeiro; validar captura RAW, revisões, leitura e falha de publicação antes de escolher fontes de negócio.

## Avaliação e handoff

Não existe baseline numérico consolidado nesta entrega. Medir primeiro um executor com revisão, antes de comparar automação ou paralelismo.

| Métrica | Registro |
|---|---|
| Sucesso | Critérios atendidos e evidências aceitas |
| Intervenção e retrabalho | Quantidade e motivo de correções/reaberturas |
| Regressão | Comportamento validado que deixou de funcionar |
| Continuidade | Retomada sem reconstruir histórico privado |
| Roteamento | Skill correta, indevida ou ausente em cenários definidos |
| Controle | Ação fora do permitido efetivamente bloqueada |
| Eficiência e custo | Tempo, contexto e consumo observável; lacunas declaradas |

O handoff, na especificação ativa, contém objetivo, autorização, arquivos, resultados, descobertas, hipóteses, pendências e próxima ação permitida. Memória automática do harness é auxiliar; não substitui esse registro.
