# FND-001: fundação documental

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável pelo projeto. Data da entrega: 02/12/2026; handoff atualizado em 09/12/2026. Autoridade de aceite: responsável pelo projeto. Entrega: FND-01. Situação: documentação verificada pelo executor, commitada e enviada com autorizações específicas do responsável.

## Problema e objetivo

O projeto depende de contexto privado e de sessão. Não há documentação pública suficiente para outro autor ou agente compreender responsabilidades, reconhecer limites e continuar o trabalho com evidências.

O objetivo desta entrega é registrar a referência arquitetural e o procedimento de desenvolvimento, sem implementar o runtime. Uma futura sessão deve conseguir identificar o escopo autorizado, as propostas e o próximo passo sem reconstruir o histórico do chat.

## Proposta, escopo e exclusões

Criar exatamente os seis documentos abaixo. Preservar .gitignore, .local/, .venv/ e o Friedman. A autorização inicial recebida na sessão cobriu a criação da entrega FND-01. Posteriormente, o responsável autorizou o primeiro commit com o título `docs: add platform architecture and development guidelines`, incluindo esses documentos e o .gitignore preexistente, e depois autorizou seu envio. Essas autorizações foram utilizadas para esta entrega; não abrangem novos commits, novos envios, bootstrap ou instalações.

| Arquivo permitido | Responsabilidade |
|---|---|
| README.md | Entrada pública e estado real do projeto |
| AGENTS.md | Instruções permanentes e caminhos de consulta |
| docs/architecture.md | Responsabilidades, camadas, alternativas e evolução |
| docs/development.md | Especificações, contexto, verificação, skills e handoff |
| docs/evidence/2026-12-02-environment.md | Diagnóstico sanitizado e alcance das provas |
| specs/0001-foundation.md | Esta demanda, critérios, evidências e continuidade |

Ficam fora do escopo: código de produto, ferramentas de bootstrap, dependências, configurações globais, skills executáveis, worktrees, hooks, CI, recursos remotos, novas fontes, regras financeiras e funcionalidades do Friedman. Condições permanentes de operação: [AGENTS.md](../AGENTS.md#condições-operacionais).

## Arquitetura, impacto e alternativas

Separar instruções curtas, arquitetura, procedimentos, fatos datados e a demanda ativa. As fontes canônicas estão identificadas em [desenvolvimento](../docs/development.md#autoridade-e-orçamento-de-contexto). A documentação pública não exige acesso a caminhos privados.

A alternativa de um único documento extenso aumentaria o contexto carregado em toda tarefa. Criar toda a estrutura e todos os agentes antecipadamente acrescentaria mecanismos sem consumidores. A proposta seleciona referências por necessidade e posterga automação até existir uso real.

O impacto desta entrega é documental. RAW, BRONZE, SILVER, GOLD, SERVING, framework e controles são propostas descritas na [arquitetura](../docs/architecture.md), não recursos implantados. Não há mudança de stack ou aprovação da proposta financeira anterior.

## Tarefas e dependências

| ID | Objetivo e saída | Dependência | Critério de conclusão |
|---|---|---|---|
| FND-01-A | Conferir estado e preservar entradas existentes | Autorização documental | Escopo e arquivos preexistentes identificados |
| FND-01-B | Criar os seis documentos permitidos | FND-01-A | Responsabilidades e caminhos de leitura cobrem a proposta |
| FND-01-C | Verificar escopo, links, texto e preservação | FND-01-B | Resultados registrados, sem falha documental conhecida |
| FND-01-D | Entregar documentos para revisão do responsável | FND-01-C | Arquivos e limitações apresentados; aceite ainda depende do responsável |

A revisão do executor verifica consistência; não substitui revisão independente nem aceite do autor. Não há dependência de pacote Python ou serviço remoto para concluir esta entrega.

## Critérios de aceitação

| ID | Condição verificável |
|---|---|
| AC-01 | Existem apenas os seis novos documentos previstos, além do .gitignore preexistente não rastreado |
| AC-02 | Arquivos preexistentes examinados mantêm seus hashes; nenhum conteúdo privado foi copiado integralmente |
| AC-03 | Links locais e âncoras resolvem para documentos existentes |
| AC-04 | Fontes, autoria, fatos, propostas e limites estão identificados; documentação não afirma pipeline ou controle implementado |
| AC-05 | Requisitos financeiros permanecem sob a autoria de negócio; não há novas fórmulas, produtos ou fontes aprovadas por inferência |
| AC-06 | Instruções permanentes são curtas e referências são consultadas por necessidade |
| AC-07 | Há procedimento de especificação, evidência, revisão e handoff, com roadmap separado da autorização atual |
| AC-08 | Não houve instalação, mudança de infraestrutura, worktree ou alteração do Friedman; commit e envio dependem de suas autorizações específicas |

## Verificações permitidas nesta entrega

- Consultas locais de leitura do Git, leitura dos arquivos autorizados e comparação de hashes das entradas existentes.
- git diff --check para alterações rastreadas; como os documentos são novos, esse resultado sozinho não os verifica.
- Inspeção dos seis arquivos novos, incluindo espaços no fim de linha, UTF-8, caracteres invisíveis suspeitos, marcadores de conflito e links/âncoras locais.
- Revisão manual de escopo, responsabilidades, fontes, contradições e alegações de capacidade.

Verificações auxiliares podem ser executadas em memória com a biblioteca padrão do Python, sem instalar pacotes, gerar arquivos de produto ou acessar a rede. Não adicionar arquivos ao índice para obter um diff. Resultados e seus limites serão registrados abaixo.

## Riscos e descobertas

| Risco ou descoberta | Tratamento |
|---|---|
| Continuidade privada ainda descreve a prioridade antiga | Documentação pública registra a direção atual; arquivo privado permanece preservado nesta entrega |
| Repositório sem commit-base | Adiar worktrees até commit expressamente autorizado |
| CLI e extensão Claude têm versões diferentes | Validar descoberta por superfície; adaptador depende de entrega posterior |
| Acervo pessoal de skills tem duplicações | Não importar indiscriminadamente; procedimentos do projeto têm nomes próprios |
| Ferramentas expostas não comprovam acesso autenticado | Registrar alcance e exigir teste específico quando houver necessidade |
| Instruções podem ser confundidas com imposição técnica | Documentar ausência de bloqueios e validar futuros controles por testes negativos |
| Links e capacidades externas mudam | Registrar data e revalidar quando a decisão depender deles |

## Evidências e resultado

A inspeção do ambiente está em [evidência datada](../docs/evidence/2026-12-02-environment.md). Em 02/12/2026, foi executada uma verificação transitória em memória, por .venv/Scripts/python.exe -B -, com biblioteca padrão e sem criar arquivo de script. A verificação estática retornou código zero para os seis documentos e 21 links/âncoras locais, após corrigir uma referência que omitia o acento do título de destino.

| Verificação | Resultado observado |
|---|---|
| Escopo de arquivos novos | Seis documentos previstos e .gitignore preexistente; nenhum arquivo adicionado ao índice |
| Preservação | Cinco hashes SHA-256 conferidos: .gitignore e os quatro Markdown preexistentes de .local/; todos inalterados |
| Texto | UTF-8 válido, newline final, sem espaços finais, marcadores de conflito, placeholders ou caracteres invisíveis suspeitos detectados |
| Referências locais | 21 links/âncoras válidos na inspeção estática |
| Caminhos pessoais | Nenhum caminho absoluto local detectado nos novos documentos |
| git diff --check | Código zero; complementado pela leitura direta dos arquivos novos |
| Git | main sem primeiro commit; índice vazio; sete arquivos não rastreados esperados |
| Revisão do executor | Escopo, autoria de negócio, capacidades planejadas e fronteiras de autorização conferidos |

As versões dos outros cinco documentos conferidos na entrega inicial são identificadas pelos hashes abaixo. Esta tabela é um registro histórico do conteúdo no commit 6bb943f, não uma exigência de que futuras revisões mantenham esses hashes. O hash desta especificação foi emitido na verificação final, fora de seu próprio conteúdo, evitando autorreferência.

| Arquivo | SHA-256 |
|---|---|
| README.md | 16b68ef10f419fa4dfe0b23a806dbf6de23d38b7e256e13ac653ade821d8355d |
| AGENTS.md | d5d0345b015153ae4f649721496731c4043cc532e141ae91c19b4de84c144c00 |
| docs/architecture.md | 2699ae22d348d25a5bb9d3c0fe937f1529b530d168cc982e78233fb0a72039b4 |
| docs/development.md | aceadc02ea4a8f02d70a71930712708d3aa650f633e478deb0b52d14cb899ffc |
| docs/evidence/2026-12-02-environment.md | 27d21ed1fee22158aeca09136f7f263968d980e26d4f8525f5d0c4e3d303aef4 |

Resultado da verificação inicial: FND-01-A, B e C executadas; documentos apresentados ao responsável em FND-01-D. Os critérios técnicos AC-01 a AC-08 foram conferidos dentro desse alcance. Não houve teste de produto, renderização de Markdown/Mermaid, revalidação online de links externos, medição exata de tokens ou revisão independente. A ausência dessas verificações não será apresentada como aprovação técnica independente.

O responsável autorizou posteriormente o primeiro commit, com título em inglês conforme o padrão do Friedman: `docs: add platform architecture and development guidelines`. Os seis documentos e o .gitignore original foram incluídos no [commit 6bb943f](https://github.com/Henri-fernandes/banking-data-platform/commit/6bb943f5fd0ef9a2016d5c62ce83b65763f8b5d0). Após autorização separada, `git push -u origin main` concluiu com sucesso em 02/12/2026. A consulta `git ls-remote --heads origin refs/heads/main` confirmou o SHA completo `6bb943f5fd0ef9a2016d5c62ce83b65763f8b5d0` no remoto.

Em 03/12/2026, a conferência local encontrou main limpa e `git rev-list --left-right --count HEAD...origin/main` retornou `0 0`. Essa leitura usa a referência local de acompanhamento; não é uma nova consulta ao remoto. A publicação descrita acima é evidência da execução anterior. Naquela etapa, a atualização deste handoff e a próxima especificação ainda não possuíam autorização de commit ou envio. Em 09/12/2026, o responsável autorizou avançar com o commit da FND-002, que inclui esta atualização; seu envio permanece separado.

## Roadmap posterior, sem autorização de execução

| Incremento | Resultado esperado e pré-requisito |
|---|---|
| Bootstrap local | Interpretador explícito, pacote e dependências justificados; nova proposta e autorização |
| Verificador e CI | Mesmos checks locais/remotos, falhas relevantes e permissões verificadas |
| Procedimentos como skills | Rotina exercitada, roteamento e conclusão avaliados |
| Segunda superfície de agente | Descoberta de instruções e paridade do procedimento |
| Exercício de handoff | Outra sessão retoma demanda pelo conhecimento previsto |
| Primeiro fixture de dados | Ciclo RAW, revisão e validação sem significado financeiro |
| Primeiro pipeline real | Requisito de fonte e negócio recebido e aprovado |
| Reutilização e Serving | Mecanismos comuns demonstrados e contrato de consumo aprovado |

Cada incremento exige especificação proporcional ao seu escopo. A futura proposta de bootstrap considera venv/pip existentes antes de decidir uv. A criação de parser, CLI, MCP, abstrações ou scheduler exige problema concreto, não somente previsão no roadmap.

## Handoff

A entrega FND-01 foi publicada no commit registrado acima. A próxima demanda é a [FND-002](0002-local-bootstrap.md), inicialmente limitada à especificação e atualização documental autorizadas em 03/12/2026. Sua implementação, instalações, novos commits e envios não decorrem das autorizações da FND-01. Conferir a especificação ativa e as instruções do responsável antes de agir.
