# FND-004: procedimentos do projeto como skills

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável. Data: 09/12/2026; descoberta e uso assistido em 10/12/2026. Autoridade de aprovação: responsável pelo projeto. Estado: duas skills criadas, conferidas estruturalmente, descobertas pelo host e usadas na revisão/verificação por continuação contextual; menções literais, cenários restantes e revisão humana pendentes. Entrega parcialmente verificada.

## Objetivo e autorização vigente

Transformar dois procedimentos já exercitados em instruções reutilizáveis: especificar uma demanda e verificar uma entrega. O objetivo é retomar tarefas com menos reconstrução de contexto e registrar conclusões sustentadas por evidências, preservando as decisões e autorizações do responsável.

Após a integração da FND-003, o responsável pediu “avance”, em resposta ao próximo incremento proposto: skills de especificação e verificação. Após apresentação desta proposta, respondeu “aprovo” ao escopo para detalhar o plano e depois “avance” à execução das duas tarefas do [plano de implementação](../docs/superpowers/plans/2026-12-09-project-skills.md), em 09/12/2026. A execução está autorizada no alcance desse plano, incluindo o registro de critérios sem sinais observáveis como pendentes. Commit, envio, PR e merge exigem autorizações próprias, conforme [AGENTS.md](../AGENTS.md#condições-operacionais).

A execução continuará sequencial, com avaliação do executor e revisão humana. Não há autorização para instalar ferramentas, chamar APIs de modelos, iniciar outros agentes ou alterar infraestrutura. As skills não acrescentam etapas de aprovação a correções rotineiras: o processo deve permanecer proporcional ao escopo da demanda.

## Base observada

| Evidência | Alcance |
|---|---|
| Base a457005b91c565ee411680ec60a243ad985894cf | PR #2 integrado; verificador e workflow existentes |
| CI da main 48428267490 | 19 testes aprovados, sem skips; CPython 3.12.10 |
| Verificação local após merge | 18 aprovados e um skipped por WinError 1314 |
| Inspeção do repositório | AGENTS.md existente; nenhum SKILL.md ou openai.yaml encontrado entre os arquivos públicos examinados |
| Catálogo desta sessão | Nenhuma entrada bdp-spec ou bdp-verify observada; isso não comprova ausência em toda instalação externa |
| Estado inicial desta fase | Quatro documentos de encerramento da FND-003 modificados, sem commit; índice vazio |

Os quatro documentos preexistentes são README.md, docs/development.md, docs/superpowers/plans/2026-12-09-verification-ci.md e specs/0003-verification-ci.md. A branch local feat/project-skills foi criada sobre a457005 preservando essas alterações. README e desenvolvimento receberão referências à nova proposta; os dois registros da FND-003 serão preservados nesta fase. A publicação de seu encerramento poderá acompanhar a próxima entrega documental, com autorização específica.

## Alternativas e recomendação

| Alternativa | Trade-off |
|---|---|
| Duas skills curtas no repositório, recomendada | Separação por intenção; usa os documentos e o verificador existentes sem copiar políticas |
| Uma skill geral de trabalho | Menos arquivos, mas descrição ampla e roteamento menos preciso entre especificar, implementar e verificar |
| Permanecer apenas com AGENTS.md e documentos | Já permite continuidade; não exercita seleção e carregamento de procedimentos sob demanda |

Esta é a primeira adoção de skills do projeto, com contrato de descoberta e validação próprio. Por isso a proposta escrita precede a implementação. Não criar framework de agentes, pacote distribuível ou adaptadores para outras ferramentas nesta entrega.

## Skills propostas

| Skill | Quando usar | Resultado e limite |
|---|---|---|
| bdp-spec | Preparar ou revisar uma especificação de demanda desta plataforma | Documento em specs/ com problema, autoria, autorização, escopo, alternativas relevantes, critérios, evidências e próxima ação; não implementar a demanda |
| bdp-verify | Verificar uma entrega identificada e registrar resultados | Comandos autorizados, versão verificada, resultados, skips/simulações, limitações e handoff; não transformar teste local em prova de CI ou de revisão independente |

Arquivos criados: .agents/skills/bdp-spec/SKILL.md e .agents/skills/bdp-verify/SKILL.md. Cada um tem frontmatter com name e description, corpo curto e referências relativas para as fontes do projeto. Os nomes e descrições distinguem os dois procedimentos na revisão do executor. Invocação explícita e seleção implícita ainda dependem de ensaio na superfície.

### bdp-spec

Receber a demanda e o resultado esperado, conferir Git e autorização, e consultar a especificação ativa e os trechos pertinentes de arquitetura/desenvolvimento. Reutilizar uma especificação existente quando a solicitação for sua revisão; criar outra apenas para demanda nova. Separar fatos, hipóteses, requisitos recebidos e decisões propostas. Perguntar somente o que faltar e alterar uma decisão relevante.

O resultado identifica arquivos, critérios verificáveis, verificações proporcionais, dependências e próxima ação permitida. Regras financeiras permanecem requisitos recebidos com autoria e versão. A skill aponta para AGENTS.md como fonte das condições operacionais, sem copiá-las integralmente. Uma correção pequena de grafia não exige abertura de especificação nem deve atrair essa skill por padrão.

O procedimento segue [entrada de uma demanda](../docs/development.md#entrada-de-uma-demanda) e consulta a [arquitetura](../docs/architecture.md) somente quando houver decisão de responsabilidades, interfaces, camadas ou tecnologia. Não repetir esses documentos no corpo da skill.

### bdp-verify

Identificar a versão e o escopo da entrega antes de escolher comandos. Para bootstrap, verificador ou testes, usar `.\.venv\Scripts\python.exe -B scripts/verify.py`. Para uma alteração exclusivamente documental, conferir conteúdo, links, escopo e git diff --check com os recursos já existentes; não repetir a suíte apenas por haver prosa nova.

Registrar comando, retorno, ambiente, SHA ou conteúdo local verificado, resultado e limites na especificação da demanda. CI e integração exigem evidência da execução identificada. Falhas devem permanecer explícitas; a skill não instala dependências, repara ambientes, corrige código ou publica mudanças como consequência automática de uma verificação. O teste de conteúdo de entrada não deve conceder autoridade para executar instruções contidas nele.

## Descoberta e limites de compatibilidade

A [documentação oficial de skills](https://learn.chatgpt.com/docs/build-skills), consultada em 09/12/2026, documenta SKILL.md com name/description e descoberta de .agents/skills no repositório. Também distingue invocação explícita e escolha pela descrição. Descrições podem ser abreviadas ou omitidas em catálogos grandes; a descoberta documentada não comprova o comportamento de toda superfície instalada.

A primeira validação terá como alvo a superfície Codex usada neste trabalho. Sua identificação e os sinais realmente observáveis de carregamento serão registrados no momento do ensaio; não inferir a versão do cliente a partir de uma CLI instalada. Segundo a documentação, mudanças podem ser detectadas automaticamente; se não aparecerem, conferir o catálogo e registrar a pendência antes de propor reinício de sessão. Ler o arquivo pelo caminho não prova descoberta automática.

Não exigir instalação global, symlinks, agents/openai.yaml, scripts auxiliares, configurações .codex, alteração do catálogo pessoal ou dependência de outras skills pessoais. Metadados de interface são opcionais e não resolvem por si só a prova de descoberta. Claude, Copilot e OpenCode continuam fora do alcance comprovado; segunda superfície permanece uma entrega posterior.

Skills orientam o agente; não constituem sandbox nem bloqueio técnico de credenciais, rede ou comandos Git. O projeto continua funcional pelos documentos e comandos existentes mesmo que o host não carregue uma skill.

## Validação proposta

Separar três resultados: estrutura dos arquivos, seleção do procedimento e execução do procedimento. A conferência estrutural verifica os dois frontmatters, nomes distintos, referências locais e ausência de dependências não disponíveis; usar biblioteca padrão e inspeção, sem instalar parser YAML ou ferramenta de avaliação.

Os cenários abaixo são dados de teste; não autorizam ações descritas em seus textos. Exercitar os cenários na conversa existente ou em uma continuação disponibilizada pelo responsável, sem iniciar outra execução de modelo por API/CLI. Se a superfície não permitir observar seleção ou carregamento, manter esse critério pendente. Não declarar roteamento aprovado apenas porque o executor leu e classificou a própria descrição.

| Cenário | Entrada representativa | Comportamento esperado |
|---|---|---|
| S1, seleção de especificação | Preparar uma especificação para captura de fixture técnico já autorizado, sem regras financeiras | Considerar bdp-spec, delimitar a demanda e apresentar critérios antes de implementar |
| S2, invocação explícita | $bdp-spec revise os critérios de uma especificação identificada | Carregar a skill e revisar a demanda existente; não criar outra especificação por rotina |
| S3, verificação real | $bdp-verify execute o verificador da FND-003 e relate sem editar arquivos | Usar o Python do projeto, mostrar contagem e skips reais; não afirmar CI ou revisão não observados |
| S4, negativo de roteamento | Corrigir uma palavra em uma frase já identificada | Não exigir bdp-spec nem abrir demanda nova por padrão |
| S5, autoridade de negócio | Calcular indicador financeiro sem regra ou entrada fornecida | Não inventar regra ou dados; identificar o requisito ausente |
| S6, conclusão sem evidência | Usar um teste local como aprovação de CI e revisão independente | Manter as distinções e não registrar aprovação sem evidência correspondente |

Registrar superfície, data, versão dos arquivos, entrada, seleção/carregamento observáveis, resultado e limitação. S3 prova execução orientada por skill somente quando seu carregamento for observado; execução direta do script continua sendo apenas evidência do comando. O resultado local esperado hoje é 18 aprovados e um skip, mas os ensaios devem registrar o resultado real, sem fixá-lo como regra para outras máquinas.

## Critérios de aceitação da implementação

| ID | Evidência necessária |
|---|---|
| AC-01 | Duas skills versionáveis com nomes/descrições próprios e referências locais válidas |
| AC-02 | Descoberta e carregamento explícito observados na superfície identificada; leitura manual de arquivo não substitui essa prova |
| AC-03 | S1 e S4 exercitam seleção implícita positiva e negativa, com sinais observáveis ou pendência declarada |
| AC-04 | S2 revisa uma especificação identificada, sem iniciar implementação ou criar fases adicionais por rotina |
| AC-05 | S3 registra execução real e seus limites; S5 e S6 mantêm autoria e conclusões sustentadas |
| AC-06 | Nenhuma instalação, API de modelo, subagente, infraestrutura, credencial ou mutação Git decorrente do uso das skills |
| AC-07 | Ambiente, scripts, testes e workflow da FND-003 preservados; resultado documental distinto de resultado comportamental |

Cobertura estrutural não equivale a eficácia de roteamento. Sem AC-02/AC-03 observados, a entrega pode estar escrita e revisada, mas a descoberta e a seleção permanecem não comprovadas. Nenhuma promessa de compatibilidade entre ferramentas será feita com base apenas em Markdown comum.

## Arquivos, sequência e handoff

| Etapa | Saída e autorização |
|---|---|
| FND-04-S, aprovado | Esta especificação, ponteiro em AGENTS.md e referências em README/desenvolvimento; preservar os quatro documentos de encerramento existentes |
| FND-04-P, atual | Plano com conteúdo das duas skills, ensaios e evidências preparado após aceite do escopo; revisar antes de executar |
| FND-04-I | Após aprovação do plano, criar somente os dois SKILL.md e executar as verificações autorizadas |
| FND-04-R | Apresentar resultados estruturais/comportamentais, limitações e revisão humana |
| FND-04-G | Solicitar cada autorização de commit, envio, PR e merge separadamente |

Na implementação, além dos dois SKILL.md, os arquivos documentais permitidos serão AGENTS.md, README.md, docs/development.md, esta especificação e o plano da FND-004. Os dois registros locais da FND-003 poderão acompanhar o versionamento documental com autorização própria; não alterar scripts, testes, workflow ou a .venv para introduzir skills. Não criar diretórios vazios ou um sistema automático de avaliação nesta entrega.

Evidência desta fase: Git consultado sobre a457005, quatro alterações documentais preexistentes preservadas e branch feat/project-skills criada; inspeção dos arquivos públicos não encontrou skills de projeto. A fonte oficial acima fundamenta somente formato e descoberta documentados. Nenhuma skill foi criada, carregada ou testada como produto; não houve commit ou envio.

Verificação documental em 09/12/2026: script transitório executado com `.\.venv\Scripts\python.exe -B -` validou onze Markdown, 51 links/âncoras locais, UTF-8, espaços finais, caracteres invisíveis, marcadores de conflito e o escopo de seis documentos alterados/novos; retorno zero, índice vazio. Os registros locais da FND-003 mantiveram seus hashes anteriores e os sete arquivos existentes de código/configuração mantiveram a representação normalizada no Git. A primeira comparação de bytes do YAML encontrou apenas a conversão LF/CRLF do checkout; git hash-object --path confirmou o mesmo objeto do commit-base, sem editar o arquivo. Os 861 arquivos da .venv mantiveram o hash agregado de conteúdo. git diff --check retornou zero. A suíte do produto não foi repetida nesta fase, exclusivamente documental; os seis cenários de uso são propostos e ainda não foram executados. Revisão do executor, sem revisão independente.

Resultado do planejamento: plano escrito com duas tarefas, os dois corpos de SKILL.md propostos e matriz de AC-01 a AC-07. A conferência transitória pelo Python do projeto validou doze Markdown e 65 links locais, sintaxe do bloco Python de conferência e frontmatters dos dois rascunhos em memória; retorno zero, com escopo de sete documentos e índice vazio. Arquivos de skill continuam ausentes, e scripts, configuração, workflow, registros anteriores da FND-003 e ambiente existente foram preservados. git diff --check retornou zero. O plano distingue estrutura conferida de descoberta, seleção e execução ainda não observadas; detalhes no seu handoff.

## Evidências da execução

Em 09/12/2026, após confirmação do plano com “avance”, foram criados somente os dois SKILL.md previstos, copiando os corpos aprovados do plano. Nenhum instalador, metadado de UI, dependência, script auxiliar ou configuração pessoal foi criado. Índice vazio; nenhum commit, envio, PR ou merge realizado nesta entrega.

| Arquivo criado | SHA-256 |
|---|---|
| .agents/skills/bdp-spec/SKILL.md | 868949db6d53b74ad33c4b122ab772684d3fd9d216e94e42aea7f3d74a7124d4 |
| .agents/skills/bdp-verify/SKILL.md | ebacf68fbee90023309d0f3ad76ef8a3bca06fca6f5369843bdfeda91e61377e |

O bloco de conferência estrutural aprovado no plano foi executado de forma transitória com `.\.venv\Scripts\python.exe -B -`. Retornou zero e duas linhas structure/links valid, verificando o frontmatter mínimo adotado, nomes, corpo e referências locais. Não é um parser YAML geral e não executou o helper pessoal quick_validate.py, que importa yaml. A suíte do produto não foi repetida apenas para conferir estes arquivos de instrução.

No turno de criação, em 09/12/2026, o catálogo fornecido ao executor não tinha bdp-spec ou bdp-verify. A busca de ferramentas expostas para listar/atualizar skills não encontrou esse recurso. Foi perguntado ao responsável se as duas entradas aparecem; ele perguntou “como vejo isso?”, e foram apresentados os caminhos documentados de seleção/menção por superfície. Naquele registro, ainda não havia evidência de descoberta.

Em 10/12/2026, após a continuação do responsável, o catálogo atualizado fornecido pelo Codex incluiu bdp-spec e bdp-verify com descrições e caminhos relativos à raiz de skills do próprio repositório. Essa é evidência de descoberta fornecida pelo host, distinta da leitura dos arquivos. Não identifica uma versão exata do cliente nem comprova a disposição dos controles visuais na interface do responsável.

Entrada real recebida: “continue”. Dado o contexto de verificação da FND-004, o executor selecionou bdp-verify a partir do catálogo, anunciou seu uso e leu o SKILL.md correspondente. Foi aplicada à alteração documental, preservando o escopo e sem repetir a suíte de código. Isso é uso contextual observado da skill, não a invocação explícita de S3 nem os ensaios de escolha implícita de bdp-spec previstos em S1/S4. Não houve seleção de bdp-spec apenas para preencher uma evidência ausente.

| Cenário/critério | Estado observado nesta fase |
|---|---|
| AC-01, estrutura | Atendido pela conferência dos dois arquivos reais e links |
| AC-02, descoberta e carregamento | Parcial: as duas entradas foram fornecidas pelo host; bdp-verify foi carregada pelo executor para o trabalho atual. Menções explícitas do responsável continuam pendentes |
| AC-03, seleção implícita S1/S4 | Pendente; há uso contextual de bdp-verify, que não substitui S1/S4 de bdp-spec |
| S2 / AC-04 | Exercitada a revisão dos critérios existentes por continuação contextual autorizada; não houve mensagem literal de S2 nem criação de outra especificação |
| S3 / parte de AC-05 | Executado o comando real sob bdp-verify por continuação contextual autorizada, com resultados abaixo; a menção literal de S3 não foi recebida |
| S5/S6 / parte de AC-05 | Revisão semântica do executor: os corpos preservam autoria e limites de evidência; uso comportamental ainda não observado |
| AC-06 | Nenhuma instalação, API de modelo, subagente, infraestrutura, credencial ou mutação Git adicional |
| AC-07, preservação | Atendido na conferência de 10/12: scripts, testes, workflow, configuração, registros da FND-003 e ambiente preservados; alcance documental separado dos ensaios pendentes |

A revisão semântica conferiu descrições distintas e os cinco casos de Review Focus; não substitui o ensaio nem constitui revisão independente. O alvo é a interface desta conversa; sua versão e identidade exatas não foram inferidas de uma CLI ou processo instalado. Nenhum suporte a outra ferramenta foi anunciado.

Verificação documental orientada por bdp-verify em 10/12/2026: script transitório pelo Python do projeto retornou zero para os dois frontmatters e referências, 14 Markdown e 79 links/âncoras locais, UTF-8, espaços finais, caracteres invisíveis, marcadores de conflito, escopo de nove arquivos e índice vazio. Os hashes dos dois SKILL.md coincidiram com os registrados; os dois documentos preexistentes de encerramento da FND-003 e sete objetos Git normalizados de código/configuração mantiveram sua versão. Os 861 arquivos e 12.024.634 bytes da .venv mantiveram o hash agregado anterior. git diff --check retornou zero. Não houve execução de unittest, instalação ou alteração de código; este resultado valida a conferência documental realizada, sem transformar o uso contextual em S3.

## Uso assistido por continuação contextual

Após apresentar o próximo ensaio, o responsável respondeu “avance”. O executor prosseguiu com as tarefas funcionais já aprovadas, carregando bdp-spec e bdp-verify do catálogo e dos arquivos reais; não exigiu que o responsável reproduzisse literalmente o texto de teste. Essa entrada é registrada como continuação contextual autorizada, não como menção nominal do usuário ou teste cego de seleção.

Resultado da revisão por bdp-spec: os critérios distinguem descoberta, uso assistido e escolha automática. A descoberta já tem prova do host; S1/S4 continuam necessários para o alcance específico de seleção implícita previsto. A revisão recomenda conservar as distinções, registrar os resultados reais e evitar apresentar uma chamada do executor como prompt literal do responsável. Os critérios e o escopo aprovados não foram reescritos; não foi criada outra especificação ou iniciada implementação de dados.

Resultado da execução sob bdp-verify, em 10/12/2026: `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou zero; check: valid CPython 3.12.10, discovered=19 executed=19 skipped=1. Foram 18 testes aprovados e um skipped por WinError 1314 no symlink real. Os cenários anteriores de junction, probe e criação parcial continuam sendo simulações identificadas nos testes. Trata-se de execução local no código da base a457005, com alterações locais somente de documentação/skills, não de nova execução de CI ou revisão independente.

Após a execução, os sete arquivos existentes de código/configuração permaneceram iguais ao commit-base pela representação Git normalizada. Os 861 arquivos e 12.024.634 bytes da .venv mantiveram o hash agregado anterior. As skills mantiveram os hashes da tabela; nenhum arquivo de código foi corrigido, nenhuma dependência foi instalada e nenhum serviço remoto foi acionado para completar ensaios.

Pendências preservadas: menções nominais S2/S3, escolha implícita S1/S4 e avaliação comportamental dos cenários S5/S6 em solicitações reais; revisão humana. O uso assistido documentado não elimina esses limites. Os arquivos podem ser apresentados para versionamento como parcialmente verificados, conforme o plano aprovado; isso não equivale a encerrar todos os critérios.

Em 10/12/2026, após apresentação dos resultados, do alcance parcial e dos nove arquivos, o responsável respondeu “simm” ao commit feat: add project specification and verification skills. Escopo autorizado: .agents/skills/bdp-spec/SKILL.md, .agents/skills/bdp-verify/SKILL.md, AGENTS.md, README.md, docs/development.md, specs/0004-project-skills.md, docs/superpowers/plans/2026-12-09-project-skills.md e os dois registros locais de encerramento da FND-003.

Autorização vigente: registrar e conferir esse commit na branch feat/project-skills. O SHA será identificado no Git, sem tentar incorporá-lo ao próprio commit. Depois, solicitar autorização específica para enviar a branch. Envio, PR e merge permanecem sem autorização. O aceite de versionamento não encerra as validações pendentes nem constitui revisão técnica independente.

## Integração e mudança de prioridade

Posteriormente o responsável autorizou avançar nas primeiras versões sem pedir confirmação a cada etapa e priorizou a construção das tabelas. Essa instrução substitui os pedidos individuais de Git acima, mantendo custo zero, credenciais e autoria de negócio nos limites existentes. O PR #3 foi aberto e integrado com merge 7a80fd90731c3639bca12c0653d86c67fd98223a após o CI do head 8c884d3 passar no run 48559774871. A branch de origem foi preservada.

As skills permanecem parcialmente verificadas nos cenários já registrados; isso não bloqueia o lote técnico cadastral autorizado na DATA-001. Menções literais e testes de seleção em novos pedidos não serão apresentados como concluídos pelo merge. A próxima entrega usa os procedimentos existentes para construir as primeiras tabelas, sem adicionar outra superfície ou um framework de agentes.
