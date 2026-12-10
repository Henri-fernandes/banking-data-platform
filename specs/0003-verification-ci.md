# FND-003: verificação compartilhada e CI

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável. Data: 09/12/2026. Autoridade de aprovação: responsável pelo projeto. Estado: FND-003 integrada pelo PR #2, merge a457005; verificador comprovado localmente e workflow aprovado no PR e na main. Registro final abaixo ainda é atualização documental local.

## Objetivo e autorização vigente

O bootstrap já confere e prepara o ambiente. A execução dos testes ainda depende de um comando separado, e o repositório não possui CI. Um comando de descoberta incorreto pode encerrar com sucesso sem executar testes.

Entrega: uma entrada de verificação que reutiliza o bootstrap e executa a suíte completa, com um workflow que chama o mesmo comando no GitHub Actions. A entrega usa biblioteca padrão e um único job Windows. O primeiro run do PR comprovou a execução remota descrita nas evidências abaixo.

O responsável autorizou o merge do PR #1 e o avanço ao próximo passo. Após apresentação desta proposta, respondeu “sim” ao pedido de aceite do escopo para preparar o plano e depois “aprovo” à execução das duas tarefas sequencialmente nesta sessão, em 09/12/2026. O [plano de execução](../docs/superpowers/plans/2026-12-09-verification-ci.md) está aprovado, incluindo a preparação do workflow com provisionamento efêmero de CPython pelo setup-python no runner gratuito. A execução remota depende da publicação autorizada. As autorizações para commit, envio, PR e merge serão solicitadas separadamente, conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

## Base e fatos observados

| Evidência em 09/12/2026 | Alcance |
|---|---|
| PR #1 integrado pelo merge f4c72dc6658f011fa5c91081dceeb6af77a39e50 | Bootstrap publicado na main; histórico e branch de origem preservados |
| Suíte no merge: dez testes, nove aprovados e um skipped | Windows local; symlink real ignorado por WinError 1314 |
| Bootstrap check no merge: código zero, CPython 3.12.10 válido | Ambiente local do autor |
| GitHub informa visibility PUBLIC e isPrivate false | Condição atual para uso gratuito de runner padrão |
| Actions informa enabled true e allowed_actions all | Configuração consultada, sem alteração |
| Actions informa total_count zero | Nenhuma execução registrada na consulta; não há prova de CI operacional |

Consultas: `gh repo view Henri-fernandes/banking-data-platform --json nameWithOwner,visibility,isPrivate,url`; `gh api repos/Henri-fernandes/banking-data-platform/actions/permissions`; `gh api 'repos/Henri-fernandes/banking-data-platform/actions/runs?per_page=1' --jq '{total_count: .total_count}'`. Nenhum segredo foi consultado. A branch local de planejamento é feat/verification-ci, criada sobre f4c72dc com árvore inicialmente limpa.

## Decisão proposta e alternativas

| Alternativa | Avaliação |
|---|---|
| Um verificador compartilhado e um workflow pequeno, recomendada | Centraliza o critério de sucesso e permite testar descoberta vazia e falhas |
| Repetir comandos de bootstrap e unittest no YAML | Menos código inicial; mantém comandos distintos e exige outra solução para descoberta vazia |
| Matriz de sistemas, linters e gerenciador de pacotes | Amplia dependências e manutenção antes de existir demanda correspondente |

A arquitetura mantém a separação descrita em [desenvolvimento](../docs/development.md#verificação-e-revisão): CI executa a verificação local. Proteção de branch e revisão independente continuam sendo controles distintos.

## Contrato do verificador

Entrada implementada no Windows, a partir da raiz:

```powershell
.\.venv\Scripts\python.exe -B scripts/verify.py
```

scripts/verify.py determina a raiz pela localização do script. O comando exige execução pelo ambiente .venv deste checkout e reutiliza a validação de scripts/bootstrap.py, evitando executar a suíte com outro Python depois de apenas conferir a existência de um ambiente válido.

Após validar o ambiente, descobrir e executar todos os testes sob tests/ pelo unittest. O resultado deverá mostrar quantidade descoberta/executada e skips. Retornar zero somente com suíte não vazia, pelo menos um teste não ignorado e resultado aprovado. Falha de ambiente, erro de descoberta/importação, falha/erro de teste, zero testes ou todos ignorados retornarão código 1. Argumentos não suportados retornarão código 2.

O verificador não cria nem repara .venv, instala pacotes, acessa serviços ou altera Git. Os testes podem criar recursos temporários para exercer o comportamento; isso não autoriza mudanças no ambiente existente. A interface existente bootstrap.run(root, "check") foi reutilizada, preservando o código e o contrato público check/create.

Os testes do próprio verificador usarão suítes controladas em checkouts temporários. Não chamar o verificador contra a suíte real a partir de um teste dessa mesma suíte, o que causaria recursão. Exercitar pelo menos aprovação, falha, erro de importação, descoberta vazia, todos ignorados e execução fora da raiz. A preparação temporária poderá criar venv sem pip; não copiar o ambiente do autor.

## Contrato do workflow

| Item | Proposta |
|---|---|
| Arquivo escrito | .github/workflows/verify.yml |
| Eventos | pull_request destinado à main, push na main e workflow_dispatch |
| Executor | Um job em runner padrão GitHub-hosted windows-2025, arquitetura x64 |
| Limite | Timeout de dez minutos; cancelar execução anterior do mesmo PR/ref quando substituída |
| Permissões | contents: read; demais permissões não concedidas |
| Checkout | Action oficial, persist-credentials false |
| Python | setup-python oficial, versão lida de pyproject.toml por python-version-file |
| Dependências de Actions | Fixar checkout e setup-python por SHA completo, conferido no repositório oficial; registrar versão correspondente no plano |
| Preparação | Executar bootstrap create com o Python selecionado no runner efêmero |
| Verificação | Executar scripts/verify.py pelo Python da .venv criada |
| Dados e armazenamento | Sem download de bases, cache de pacotes ou upload de artefatos |

O job deverá verificar que o repositório permanece público antes de alocar o runner. Se a condição deixar de valer, registrar a execução ignorada como ausência de verificação. Um job skipped pode ser tratado como sucesso pelo GitHub; não será evidência de qualidade nem garantia de proteção de branch.

O fluxo usa o token automático de leitura do GitHub para checkout, sem persistir sua credencial. Não requer PAT, segredos do projeto, credenciais pessoais ou acesso ao Databricks. Não incluir pull_request_target, agenda ou publicação automática. A preparação remota pode baixar CPython e código das Actions; a verificação local continuará sem instalação ou rede própria.

Segundo a [documentação de cobrança](https://docs.github.com/en/billing/concepts/product-billing/github-actions), runners padrão hospedados pelo GitHub em repositórios públicos permanecem gratuitos; runners maiores são cobrados. A proposta depende dessa condição e não autoriza runner maior, upgrade, contratação ou mudança de plano. Não alterar configurações da conta, budgets, rulesets ou proteção de branch.

## Escopo de arquivos e exclusões

| Arquivo | Responsabilidade |
|---|---|
| scripts/verify.py | Critério compartilhado de verificação |
| tests/test_verify.py | Comportamentos de sucesso e falha em fixtures controladas |
| .github/workflows/verify.yml | Preparar ambiente efêmero e invocar o verificador |
| scripts/bootstrap.py e tests/test_bootstrap.py, se necessário | Ajuste mínimo de interface interna com regressão coberta; preservar check/create |
| README.md e docs/development.md | Comandos comprovados e limites local/remoto |
| AGENTS.md, esta especificação e plano em docs/superpowers/plans/ | Roteamento, autorização e evidências |

Após aceite do plano, foram criados o verificador, seus testes e o workflow. Bootstrap e testes anteriores permaneceram inalterados. Ficam fora da entrega pipelines, dados financeiros, Databricks, integração com Friedman, hooks, skills de projeto, dependências PyPI, Docker, suporte Linux e automação de merge.

## Critérios de aceitação da implementação

| ID | Evidência exigida |
|---|---|
| AC-01 | Ambiente ausente/inválido ou Python de outro ambiente produz falha antes da suíte |
| AC-02 | Suíte aprovada retorna zero; falhas, erros e importação inválida retornam 1 |
| AC-03 | Zero testes e todos os testes ignorados retornam 1; skips parciais aparecem no resultado |
| AC-04 | Execução fora da raiz funciona e os testes do verificador não geram recursão |
| AC-05 | Suíte completa do bootstrap e verificador passa; skips e simulações identificados |
| AC-06 | Ambiente existente e arquivos fora do escopo preservados; sem novas dependências locais |
| AC-07 | Workflow respeita eventos, runner, permissões, condição de visibilidade, timeout e SHAs propostos |
| AC-08 | Execução real no Actions registra URL, SHA verificado, status e contagem de testes; código YAML sozinho não satisfaz este critério |

Validar AC-01 a AC-06 localmente com o interpretador do projeto. Revisar AC-07 contra o contrato e fontes oficiais. AC-08 depende de autorização de envio e PR; a primeira prova poderá ocorrer no PR que introduzir o workflow. O disparo manual exige que o workflow esteja presente na branch padrão. Não considerar um job ignorado como AC-08 atendido.

## Sequência e handoff

| Etapa | Próxima ação e condição de conclusão |
|---|---|
| FND-03-S | Apresentar esta proposta e obter aceite de escopo |
| FND-03-P | Após aceite, preparar plano com tarefas, testes, versões das Actions e revisão antes da execução |
| FND-03-I | Implementar apenas com especificação e plano aprovados; executar suíte completa e preservar ambiente |
| FND-03-R | Apresentar diff e evidências; distinguir revisão do executor de avaliação independente |
| FND-03-G | Solicitar cada autorização Git separadamente; observar execução real do Actions após publicação autorizada |

Verificação documental em 09/12/2026, branch feat/verification-ci sobre f4c72dc, com alterações locais ainda sem commit: um script transitório executado por `.\.venv\Scripts\python.exe -B -` conferiu nove Markdown, 43 links/âncoras locais, UTF-8, espaços finais, caracteres invisíveis, marcadores de conflito e o escopo dos seis documentos alterados/novos; retornou zero, sem erros. Também confirmou índice vazio e ausência de scripts/verify.py, tests/test_verify.py e .github/workflows/verify.yml. `git diff --check` retornou zero. Não houve alteração de código nesta fase, portanto a suíte não foi repetida após as edições documentais; o resultado no merge está registrado acima. Revisão pelo executor, sem avaliação técnica independente. O registro da integração anterior está no [handoff FND-002](0002-local-bootstrap.md#handoff).

Fontes oficiais consultadas em 09/12/2026: [runners hospedados](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [sintaxe de workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax), [setup-python e arquivo de versão](https://github.com/actions/setup-python/blob/main/docs/advanced-usage.md#using-the-python-version-file-input), [checkout](https://github.com/actions/checkout) e [uso seguro de Actions](https://docs.github.com/en/actions/reference/security/secure-use). O plano registra checkout v7.0.1 e setup-python v7.1.0 por SHAs completos conferidos nos repositórios oficiais. A leitura de project.requires-python foi inspecionada no código da versão selecionada, que valida expressões com semver em modo loose; a seleção exata de CPython 3.12.10 ainda precisa de prova real no runner. Documentação e inspeção de código não substituem execução na conta.

Resultado do planejamento após aceite do escopo: plano escrito com duas tarefas, interfaces compatíveis e cobertura explícita de AC-01 a AC-08. A conferência transitória pelo interpretador do projeto validou dez Markdown, 47 links/âncoras locais e sintaxe dos dois blocos Python; identificou nove testes propostos e conferiu fixtures completas, escopo de sete documentos e preservação dos quatro arquivos existentes de código/configuração. Código e workflow futuros continuam ausentes, e o índice permanece vazio. Detalhes e limites estão no handoff do plano. Revisão pelo executor; nenhuma execução dos testes propostos ou avaliação técnica independente nesta fase.

## Evidências da implementação local

Execução em 09/12/2026, Windows, CPython 3.12.10, branch feat/verification-ci sobre f4c72dc, com alterações ainda sem commit. Nenhuma dependência foi instalada, nenhum recurso remoto foi criado e não houve acesso ao Databricks ou ao Friedman. O workflow está escrito e revisado estaticamente, sem prova de execução no Actions.

| Comando/verificação | Resultado e alcance |
|---|---|
| bootstrap check e suíte anterior no início | Código zero; CPython 3.12.10, nove aprovados e um skipped |
| python -B -m unittest discover -s tests -p test_verify.py -v, antes de criar o verificador | Código 1, nove falhas explícitas Verifier implementation is missing; RED esperado |
| Mesmo comando após implementação | Código zero, nove testes novos aprovados |
| python -B scripts/verify.py, integração inicial | Código zero; discovered=19 executed=19 skipped=1 |
| discover -s tests -p test_verify.py -k partial_skip -v, na revisão | RED: dois métodos executados e dois skips de subTest retornavam 1 indevidamente; GREEN após corrigir classificação |
| python -B scripts/verify.py, versão final | Código zero; 19 testes descobertos, 18 aprovados e um skipped por WinError 1314; nenhum erro ou falha |
| Preservação antes/depois da versão final | Mesmos 861 arquivos e 12.024.634 bytes da .venv; hashes dos quatro arquivos existentes de código/configuração inalterados |
| Pins e visibilidade reconferidos | Refs oficiais checkout v7.0.1 e setup-python v7.1.0 mantêm os SHAs do plano; repositório PUBLIC |

Os comandos Python foram executados com `.\.venv\Scripts\python.exe -B`. Os testes novos exercitaram criação de ambientes sem pip, subprocessos e suítes reais em diretórios temporários com espaços, inclusive a partir de outro diretório corrente. Não usaram mocks. Simulações de junction, probe e criação parcial pertencem aos testes anteriores do bootstrap; symlink real permanece skipped neste Windows.

Correção de revisão: o desenho original usava isinstance(TestCase) para classificar skips e confundia subtestes com métodos inteiros. A implementação retém referências aos casos descobertos e desconta somente skips desses objetos por identidade, sem depender de classes privadas do unittest. executed mantém o significado de testsRun; skipped também inclui subtestes e fixtures. O teste de regressão cobre a falsa rejeição, além dos casos anteriores de skip total e parcial. Custo de uma classificação errada: rejeitar uma suíte válida ou aprovar uma suíte toda ignorada; os cenários de método e classe também continuam cobertos.

| Conteúdo final | SHA-256 |
|---|---|
| scripts/verify.py | 230dd5ff8700b9b0a8eb751108670020d1d6b598f2944c3226118d41425e64b5 |
| tests/test_verify.py | 77c0124aca6c559ed83a06d12b77936dd1267857c5fef8b5864c1a076fb039c8 |
| .github/workflows/verify.yml | 45874f738f6a774e899abc9613670f763423bbd2398425c03e468858ba10205f |
| Inventário ordenado da .venv | ed3b470c2d7e2088eb05dea7cae7425679df1e00b8483fea8e4a1a8ddce2a013 |
| Pares ordenados caminho/hash da .venv | 81631d1687585d8b331c6e3799d3987c2d18fe81a93463270110240dccef04ef |
| scripts/bootstrap.py, preservado | dcfef9a38a057b2d97647d96bb88ed4ade7b98e971e58caeb85d4656a394c776 |
| tests/test_bootstrap.py, preservado | 93c6feed3cfd9fe2f60b675897065d3952b59bd69b5e3cc9646f244a9a62c77b |
| pyproject.toml, preservado | 24890614b6c2c078e921b7b1a36095e3911ac9ea57210f987664e85b1e031842 |
| .gitignore, preservado | 5d307b695afc2209eb95c5cf8afb1d75ed2f5c1ff48bf9bb5576be86157faed9 |

O fingerprint desta entrega usa caminhos relativos POSIX ordenados e JSON com separators=(",", ":"), sem timestamps/permissões; a comparação antes/depois usa o mesmo algoritmo. Difere da serialização histórica da FND-002 e não representa alteração do ambiente.

AC-01 a AC-06 possuem execução local; AC-07 tem revisão estática, sem parser YAML instalado. AC-08 permanece pendente. A autoavaliação do executor não equivale a revisão técnica independente. Não houve publicação, mudança de configurações do GitHub ou prova de operação remota.

Conferência estática final: script transitório via interpretador do projeto retornou zero ao verificar dez Markdown, 47 links/âncoras locais, sintaxe dos quatro arquivos Python e dos dois blocos Python do plano, TOML, hashes de evidência e o escopo de dez arquivos. Confirmou índice vazio, quatro arquivos existentes preservados e workflow igual ao YAML aprovado no plano. git diff --check retornou zero. Essa conferência não executou Actions nem instalou parser YAML.

Arquivos para revisão e eventual commit autorizado: AGENTS.md, README.md, docs/development.md, docs/superpowers/plans/2026-12-03-local-bootstrap.md, docs/superpowers/plans/2026-12-09-verification-ci.md, specs/0002-local-bootstrap.md, specs/0003-verification-ci.md, scripts/verify.py, tests/test_verify.py e .github/workflows/verify.yml. Os documentos anteriores incluem o encerramento autorizado da FND-002, preservado nesta entrega.

Em 09/12/2026, após apresentação dos resultados e dos dez arquivos acima, o responsável respondeu “sim” à autorização de criar um commit com o título feat: add shared verification and Windows CI. A revalidação anterior ao commit retornou zero: scripts/verify.py descobriu 19 testes, 18 aprovados e um skipped por WinError 1314. Os hashes do verificador, testes, workflow, quatro arquivos preservados e inventário/conteúdo dos 861 arquivos da .venv coincidiram com esta evidência.

## Publicação e primeira execução no GitHub Actions

Após o aceite específico de commit, foi criado ab7ad74c4d6c7f547f70e9b410dc5c7f17442f55, feat: add shared verification and Windows CI, com os dez arquivos apresentados. Autorizações separadas posteriores permitiram enviar feat/verification-ci e abrir o [PR #2](https://github.com/Henri-fernandes/banking-data-platform/pull/2) para main. O GitHub recebeu o mesmo SHA; não houve novo commit, reescrita ou merge.

| Evidência observada em 09/12/2026 | Resultado |
|---|---|
| PR #2 | OPEN; head ab7ad74c4d6c7f547f70e9b410dc5c7f17442f55; base main |
| [Execução 48426864346](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48426864346) | Evento pull_request; status completed; conclusion success |
| [Job verify 148742698035](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48426864346/job/148742698035) | Aprovado, 23 segundos; steps de seleção, criação e verificação concluídos com sucesso |
| SHA efetivamente obtido por checkout | 25e02b9ffc7e199ee0d3c97806a9e18277a7cb4d, refs/pull/2/merge |
| Origem do merge de teste | Head ab7ad74 sobre base f4c72dc6658f011fa5c91081dceeb6af77a39e50; não é um merge autorizado na main |
| Runner solicitado e imagem observada | windows-2025 x64; imagem windows-2025-vs2026, versão 20261129.326.1 |
| Seleção de Python | Extracted ==3.12.10 from pyproject.toml; Successfully set up CPython (3.12.10) |
| Criação de ambiente | create: created CPython 3.12.10 |
| Resultado remoto | Ran 19 tests; OK; discovered=19 executed=19 skipped=0 |
| Symlink real | test_symlink_is_rejected_when_supported passou no runner; restrição de privilégio continua sendo do Windows local observado |

Comandos: gh pr view 2 com head/status/checks; gh run view 48426864346 --log e --json para status, passos e SHAs; git ls-remote origin refs/pull/2/merge confirmou o SHA completo. Nenhuma credencial pessoal foi consultada ou copiada. AC-08 está atendido para o run identificado; a revisão técnica independente continua pendente. Push na main e workflow_dispatch não foram executados.

Verificação desta atualização documental: script transitório via Python do projeto conferiu dez Markdown e 47 links/âncoras locais, UTF-8, espaços finais, caracteres invisíveis e marcadores de conflito; retornou zero. Confirmou somente os quatro documentos modificados, índice vazio e nenhuma alteração de código. git diff --check retornou zero. A suíte local não foi repetida após essas edições de prosa; o resultado remoto acima corresponde ao código publicado em ab7ad74.

Estado atual: PR aberto, check verify aprovado e mergeable na consulta. Após apresentação das evidências e dos quatro documentos, o responsável respondeu “sim” ao commit docs: record first successful Windows CI run, em 09/12/2026. Autorização vigente: registrar e conferir esse commit com README.md, docs/development.md, o plano da FND-003 e esta especificação; depois solicitar autorização de envio. O SHA será identificado pelo Git. Envio desse novo commit e merge do PR exigem autorizações separadas e ainda não foram concedidos. Nenhum código de execução mudou após ab7ad74.

## Encerramento da integração

As autorizações posteriores substituíram o estado anterior: o commit documental 1efbb44b81b932e63c88a62e6943d5f6985da73c foi enviado após aceite específico; o responsável autorizou depois o merge do PR #2 com merge commit, preservando a branch de origem. O run do PR no head 1efbb44, [48428057741](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48428057741), aprovou 19 testes, sem skips.

Em 09/12/2026, gh pr merge 2 --merge --match-head-commit 1efbb44b81b932e63c88a62e6943d5f6985da73c concluiu a integração. gh pr view confirmou MERGED, merge a457005b91c565ee411680ec60a243ad985894cf. A branch feat/verification-ci foi preservada; o histórico não foi reescrito. git fetch origin main, git switch main e git merge --ff-only origin/main atualizaram a main local; HEAD e origin/main coincidiram, com árvore limpa antes deste registro documental.

| Verificação após merge | Resultado observado |
|---|---|
| [Run na main 48428267490](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48428267490) | Evento push; head a457005b91c565ee411680ec60a243ad985894cf; completed, success |
| Python no runner | Extraído ==3.12.10 do pyproject.toml; CPython 3.12.10 selecionado |
| Suíte remota | Ran 19 tests; discovered=19 executed=19 skipped=0; symlink real aprovado |
| python -B scripts/verify.py na main local | Código zero; 19 descobertos, 18 aprovados e um skipped por WinError 1314 |

O comando local usou o Python da .venv do projeto. Os logs foram consultados com gh run view 48428267490 --log; metadados por gh run list e estado por gh pr view. O disparo manual continua sem teste; revisão técnica independente não foi registrada. Não houve nova instalação ou mudança de infraestrutura além do workflow aprovado.

Conferência do encerramento: script transitório pelo Python do projeto validou dez Markdown e 47 links/âncoras locais, o escopo de quatro documentos, índice vazio e coincidência de HEAD/origin/main em a457005. Os 861 arquivos e 12.024.634 bytes da .venv mantiveram o hash agregado registrado. git diff --check retornou zero; nenhum arquivo de código foi alterado após o merge.

Handoff: integração e prova na main concluídas no alcance acima. Os quatro documentos de encerramento foram atualizados localmente, sem novo commit, envio ou PR; ficam pendentes de revisão e autorização de versionamento, podendo acompanhar a próxima entrega documental. O próximo incremento previsto no roadmap é propor procedimentos do projeto como skills, após delimitar escopo e critérios; nenhuma skill foi criada ou autorizada por este merge.
