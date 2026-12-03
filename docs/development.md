# Desenvolvimento e continuidade

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável, em 02/12/2026. Estado: procedimentos propostos na FND-01; automações não implementadas. As condições de autorização têm fonte em [AGENTS.md](../AGENTS.md#condições-operacionais).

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

CI deve reutilizar a mesma verificação local, sem permissões extras por conveniência. Hooks locais são contornáveis; CI não impede commit local. Proteção remota, sandbox e separação de permissões exigem configuração e teste próprios. AGENTS.md, Git worktree e um wrapper de comandos não substituem esses controles.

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

Fonte proposta: .agents/skills/. Criar somente após o procedimento ter sido exercitado. Não importar todo o acervo pessoal para o repositório.

| Candidata | Pré-requisito, procedimento e conclusão |
|---|---|
| bdp-spec | Demanda recebida; estruturar critérios e limites; concluir sem inventar requisitos financeiros |
| bdp-verify | Especificação e verificações autorizadas; executar e registrar; concluir com resultados e limitações |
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

As fontes oficiais consultadas em 02/12/2026 são [Codex: instruções](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Codex: skills](https://learn.chatgpt.com/docs/build-skills), [Claude: memória](https://code.claude.com/docs/en/memory), [Claude: skills](https://code.claude.com/docs/en/skills), [Copilot: instruções](https://docs.github.com/en/copilot/reference/custom-instructions-support) e [OpenCode: skills](https://opencode.ai/docs/skills/). A documentação atual não comprova o comportamento de toda versão instalada.

Hooks têm escopos e formatos próprios: [Codex](https://learn.chatgpt.com/docs/config-file/config-advanced#hooks) e [Claude](https://code.claude.com/docs/en/hooks). Testar evento, entrada, decisão e falha antes de contabilizar um bloqueio. No Claude, allowed-tools de skill concede permissões, não constitui uma lista exclusiva de ferramentas disponíveis.

## Bootstrap e organização futura

O incremento documental atual não instala nem configura runtime. Na futura proposta de bootstrap, a primeira opção é aproveitar venv e pip. Avaliar uv separadamente; não criar uv.lock sem adotar a ferramenta. Definir dependências locais/remotas, versões e mecanismo de reprodução antes de instalar.

| Componente futuro | Consumidor e condição de introdução |
|---|---|
| src/banking_data/ e tests/ | Primeiro incremento executável, com testes pela interface pública |
| pyproject.toml e lock | Primeiro pacote e dependências escolhidas; instalação reproduzível |
| .vscode/ | Configuração compartilhada necessária, sem caminhos pessoais |
| .github/workflows/ | Verificação local existente que possa ser executada no remoto |
| metadata/ | Primeiro contrato executável, sem schema manual duplicado |
| scripts/ | Procedimento operacional exercitado que justifique automação |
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
