# Diagnóstico do ambiente em 02/12/2026

Autoria: inspeção local por Codex, solicitada pelo responsável do projeto. Natureza: evidência sanitizada da Fase 0 e do início da FND-01. Não é benchmark de pipelines, auditoria completa de segurança ou teste de autenticação das ferramentas instaladas.

## Escala de evidência

- Disponível: ferramenta ou capacidade encontrada.
- Configurado: configuração identificada; pode não estar funcional.
- Operacionalmente verificado: comportamento especificado foi executado com resultado observado.
- Ausente: não encontrado no escopo pesquisado; não prova ausência em todo o computador.
- Não verificado: nenhuma execução suficiente para concluir.
- Incompatível: requisito específico não atendido pela versão ou superfície examinada.

## Repositório e ambiente local

Antes da criação dos documentos, o diretório continha .git/, .local/, .venv/ e .gitignore. Não havia arquivo rastreado, código de produto, configuração de projeto do editor, especificação pública ou CI.

| Inspeção | Resultado observado |
|---|---|
| Sistema operacional | Windows NT, build 10.0.26200.0 |
| PowerShell | 5.1.26100.9818 |
| git --version | 2.53.0.windows.1 |
| git status --short --branch | No commits yet on main; origin/main marcado como gone; somente .gitignore não rastreado |
| git remote -v | origin configurado para https://github.com/Henri-fernandes/banking-data-platform.git |
| git symbolic-ref --quiet --short HEAD | main |
| git rev-parse --verify HEAD | Sem revisão válida; saída não zero esperada para branch sem primeiro commit |
| git ls-files | Nenhum arquivo |
| git worktree list --porcelain | Somente checkout principal, HEAD sem commit |
| Hooks do repositório | Apenas arquivos .sample; nenhum hook ativo encontrado nessa pasta |
| git config --show-origin --get core.autocrlf | true na configuração da instalação Git |
| core.hooksPath e core.longpaths | Sem valor retornado nas consultas; não equivalem a auditoria completa de políticas |

O remoto não foi consultado nesta inspeção. origin/main marcado como gone descreve a referência de acompanhamento local; não prova exclusão do repositório remoto. As instruções de autorização não foram comprovadas como bloqueio técnico.

## Ferramentas

Localização no PATH foi examinada com Get-Command. Consultas de versão foram executadas sem login ou operação remota de produto.

| Ferramenta | Resultado | Alcance |
|---|---|---|
| Python do projeto | 3.12.10 | Executado por .venv/Scripts/python.exe |
| pip no projeto | 25.0.1; único pacote listado | python -m pip list --format=json --disable-pip-version-check |
| Launcher Python | Várias versões; padrão indicado 3.14 | py -0p; não selecionar interpretador implicitamente |
| GitHub CLI | 2.100.0 | gh --version; autenticação não testada |
| VS Code | 1.148.0, x64 | code --version |
| Codex CLI | 0.166.0 | codex --version; execução de demanda pela CLI não testada |
| Claude Code CLI | 2.1.238 | claude --version; execução de demanda pela CLI não testada |
| Node.js | 25.9.0 | node --version |
| npm | 11.12.1 | npm --version |
| Databricks CLI | 1.28.0 | --version em binário existente sob ferramentas de outro projeto; não está no PATH |
| uv | Não encontrado | PATH e dois caminhos usuais de instalação examinados |
| Docker | Não encontrado | PATH, caminho usual de Docker Desktop e nomes pertinentes em Program Files |
| Copilot CLI e OpenCode CLI | Não encontrados | PATH; sem conclusão sobre outras superfícies |
| Java e spark-submit | Não encontrados | PATH; necessidade local não demonstrada |

O arquivo pyvenv.cfg identifica Python 3.12.10 e include-system-site-packages=false. Não há dependência de produto instalada nessa .venv. Um executável disponível não comprova serviço, licença, autenticação ou integração operacional.

## Editor, agentes e configurações

code --list-extensions --show-versions retornou dez extensões. Entre as pertinentes: Python, Pylance, debugpy, Python Environments, openai.chatgpt 26.1123.92249 e anthropic.claude-code 2.1.334. Copilot não apareceu nessa listagem.

Não havia .vscode/, .agents/, .claude/, .github/, AGENTS.md, CLAUDE.md, pyproject.toml ou uv.lock no projeto. Nenhum AGENTS.md ou CLAUDE.md foi encontrado nos diretórios ancestrais examinados. Configurações pessoais de Codex e Claude existem, mas seu conteúdo sensível e suas permissões efetivas não foram auditados.

Entre configurações benignas examinadas do editor, files.autoSave estava em afterDelay. Os diretórios pessoais convencionais de agentes customizados de Codex/Claude não foram encontrados. O diretório pessoal .agents/skills contém 105 diretórios; o catálogo de skills da sessão apresenta nomes repetidos. Isso não equivale a 105 skills testadas ou disponíveis em todas as ferramentas.

O Claude CLI 2.1.238 antecede a versão 2.1.277 exigida pela documentação atual para leitura direta de AGENTS.md. A extensão 2.1.334 é uma superfície distinta, sem teste de carregamento neste projeto. Fonte consultada em 02/12/2026: [Claude Code: memória](https://code.claude.com/docs/en/memory).

Terminal, ferramentas de edição, pesquisa, navegador e conectores como GitHub estão expostos nesta sessão. Sua presença não comprova autorização ou conexão ao projeto. Não foram feitos testes de escrita remota, consulta de perfis ou leitura de credenciais.

## Prova histórica do Databricks

Fonte primária disponível ao executor: registro privado da prova de 30/11/2026, lido em 02/12/2026. Este é seu resumo público sanitizado; os retornos brutos de API não integram esta entrega.

Na prova histórica, OAuth pessoal pelo CLI e cinco consultas pela Statement Execution API concluíram com sucesso. A massa tinha seis registros em VALUES, sem criar tabelas: PF/PJ, atrasos 29/30/31 e saldo de R$ 100 por registro. As consultas verificaram SELECT 1, fronteiras inclusivas de atraso e um parâmetro com sintaxe SQL tratado como valor literal. O warehouse foi parado e STOPPED foi confirmado ao final daquela execução.

O resultado comprova leitura externa parametrizada no ambiente daquela data. Não comprova renovação autônoma, SQL Connector Python, identidade de serviço, RLS/grants, segregação por visitante, tabelas persistidas, adapter Friedman ou backend com o computador desligado. Não houve nova consulta ao Databricks nesta entrega; seu estado atual não foi inspecionado.

## Preservação e fontes

A inspeção não instalou dependências, executou containers, alterou infraestrutura, acessou credenciais ou modificou o Friedman. A autorização posterior cobre criação documental, descrita na [especificação](../../specs/0001-foundation.md).

O diagnóstico não substitui a revalidação de versões ou capacidades quando necessárias. Limites atuais foram consultados na [documentação oficial Databricks Free](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations); não foram medidos por esgotamento de cotas.

Evidências de conclusão dos novos documentos ficam na especificação, separadas deste inventário histórico.
