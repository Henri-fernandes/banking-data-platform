# Arquitetura de referência

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável pelo projeto, recebidas em 02/12/2026. Autoridade de aprovação: responsável pelo projeto. Estado: proposta documentada na entrega FND-01; revisão final dos artefatos pendente.

## Decisões existentes e propostas

As condições operacionais estão em [AGENTS.md](../AGENTS.md#condições-operacionais). Python local e Databricks Free Edition são a direção existente. A leitura externa foi comprovada no alcance descrito na [evidência](evidence/2026-12-02-environment.md#prova-histórica-do-databricks).

Em 11/12/2026, o responsável aprovou a organização alvo de catálogos por camada, schemas por domínio e nomes de negócio em português. A [decisão 0001](decisions/0001-layer-catalog-naming.md) registra o motivo, alternativas, mapeamento e fases de migração. Ao definir nomes/namespaces, usar essa decisão e o [vocabulário cadastral](../GLOSSARY.md). A [inspeção somente leitura da DATA-013](../specs/0017-catalog-capability-inspection.md) não confirmou a capacidade de criar catálogos na nossa Free: privilégios efetivos e armazenamento para novos catálogos permanecem inconclusivos. Os nomes físicos atuais e seus contratos permanecem em uso até uma migração preparada, verificada e especificamente autorizada.

Nas extensões autorizadas de 14/12/2026, a tentativa REST de criação de raw sem storage_root foi recusada, mas uma única declaração CREATE CATALOG raw pela via SQL teve sucesso. A API confirmou o catálogo gerenciado, comentário/owner esperados e metadados de armazenamento, com isolation_mode OPEN; nenhuma segregação de acesso foi configurada/testada. O warehouse inicialmente STOPPED terminou STOPPED após acompanhamento adicional da parada. A prova cobre somente raw, sem criar outros catálogos, schemas de negócio ou tabelas. O desenho aceito permanece; a alternativa workspace não foi selecionada.

A [DATA-014](../specs/0018-layer-domain-ddl-preparation.md) concretiza o DDL local dos cinco objetos B com namespaces/colunas em português, preservando tipos, nulabilidade, grão e conteúdo. A representação física tem marcador layer_domain_pt_v1; contratos semânticos v1 permanecem. Verificação do SELECT traduzido sobre SQLite não comprova parser Spark ou migração Delta. Naquela entrega, plano, preflight e carregador do layout novo permaneciam por preparar; a DATA-015 abaixo dá continuidade.

A [DATA-015](../specs/0019-layer-domain-loader-preparation.md) implementa separadamente o plano/preflight/carregador para os nomes alvo, reutilizando validação do B, normalização e transporte. O mapeamento físico versionado não altera os contratos semânticos v1 ou os bytes de origem. O plano vincula conteúdo esperado, DDL e dependências por hash antes de autenticar. Preflight inspeciona nomes, owner, comentários/marcadores, assinaturas e conteúdo existente antes de criar/gravar. RAW pending, reconciliação das fontes, promoção e um MERGE das publicações precedem a Silver; replay completo somente confere. Testes simulam metadata/DDL/MERGE e executam projeções/junções/páginas em SQLite, sem provar parser Spark/Delta ou permissões na conta. Um escritor e ausência de transação entre catálogos permanecem limites. A execução remota do plano depende de autorização própria; os consumidores existentes continuam nos nomes anteriores.

A [DATA-016](../specs/0020-layer-domain-execution.md) executou o plano autorizado: bronze/silver, cinco schemas e cinco objetos B criados em português; quatro tabelas Delta gerenciadas e uma view. Carga e replay corresponderam a todos os valores/bytes esperados: quatro RAW, 27 UFs, 900 cadastros/Silver, três publicações e 300 clientes distintos. As últimas 127 declarações SQL foram somente SELECT no replay. O warehouse inicialmente STOPPED terminou STOPPED confirmado. A prova cobre o fluxo normal desse layout na conta; falhas/retomada continuam simuladas. Os antigos objetos, contratos e consumidores permanecem, sem configurar grants/RLS ou identidade de serviço.

O primeiro fixture cadastral implementa preservação dos bytes RAW e publicação Bronze em SQLite e em tabelas Delta no Databricks Free. Contratos financeiros, framework reutilizável, Serving e ambiente multiagente permanecem propostos. A proposta financeira anterior à Fase 0 não foi aprovada; produtos, taxas, período da carteira, volume de negócio e fontes prioritárias aguardam requisitos de negócio.

Os estudos originais de Quenching e SAFRA não foram fornecidos entre as referências locais examinadas. Seus princípios foram recebidos como orientação autoral; este documento não reproduz ou atesta implementações desses frameworks.

## Responsabilidades e integração

| Responsabilidade | Autoridade |
|---|---|
| Significado financeiro, indicadores, fórmulas e perguntas de negócio | Responsável de negócio e frente Friedman |
| Ingestão, processamento, qualidade, armazenamento, metadados e publicação | Banking Data Platform |
| Autenticação do atendimento, agentes, interpretação e apresentação | Friedman |
| Interface, compatibilidade e autorização de consumo | Contrato aprovado entre os projetos |

A plataforma pode implementar na Gold uma fórmula recebida e aprovada. O contrato identifica autoria, versão do requisito, implementação e exemplos de resultado aprovados. O consumidor não mantém uma segunda implementação da mesma fórmula.

A integração não importa código interno nem usa caminhos locais do outro repositório. Seu contrato deve identificar produto, versão, schema, unidades, parâmetros permitidos, referência temporal, atualização, origem, escopo de acesso, qualidade e comportamento de indisponibilidade.

Um filtro informado pelo chat não concede acesso. O escopo deve decorrer da identidade autorizada e ser aplicado antes de agregações, caches, exportações e respostas. Identidade de serviço, segregação por visitante e operação em nuvem ainda precisam de validação própria. A responsabilidade por chunks, embeddings, índices vetoriais e recuperação permanece aberta até um contrato de integração.

## Fluxo de dados

```mermaid
flowchart LR
    F[Fontes aprovadas] --> R[RAW: originais e revisões]
    R --> B[BRONZE: estrutura de origem]
    B --> S[SILVER: contratos e qualidade]
    S --> G[GOLD: produtos aprovados]
    G --> V[SERVING: interface de consumo]
    V --> C[Consumidores]
    M[Metadados e evidências] -.-> R
    M -.-> S
    M -.-> V
```

| Camada | Responsabilidade | Contrato e falha |
|---|---|---|
| RAW | Preservar bytes originais, fonte, referência lógica, hash, extração e revisão | Artefato verificável; falha de captura não produz entrada válida |
| BRONZE | Interpretar o formato e estruturar registros sem redefinir sua semântica | Vínculo com RAW e erros de leitura identificados |
| SILVER | Tipar, normalizar, integrar, deduplicar e aplicar qualidade aprovada | Chaves, nulabilidade e condições de rejeição explícitas |
| GOLD | Construir produtos definidos pelos consumidores | Grão, unidades, população e regra versionados |
| SERVING | Disponibilizar uma versão compatível e autorizada | Atualização, qualidade e escopo de acesso observáveis |

Cada passagem terá entradas, saídas e critérios de publicação. Serving pode ser uma view sobre Gold. Materialização adicional dependerá de uma necessidade demonstrada.

RAW é distinta da estruturação Bronze. Documentos também podem ser preservados em RAW; extração de texto e metadados exige contrato próprio. Entrada documental não implica indexação vetorial.

Na [DATA-001](../specs/0005-customer-fixture-tables.md), raw_artifact retém CSV sintético e metadados; bronze_customer_reference estrutura os registros por revisão; bronze_customer_current seleciona a última revisão válida. SQLite demonstra os comportamentos de engenharia sem servidor adicional. A [DATA-002](../specs/0006-databricks-customer-fixture.md) executa o mesmo lote em Delta e confere conteúdo exato na conta Free com identidade pessoal. Não há Silver/Gold financeira implementada nesse fixture.

A [DATA-005](../specs/0009-local-customer-geography.md) implementa o primeiro relacionamento local da DATA-004, em outro banco. RAW guarda JSON IBGE e CSV sintético; Bronze interpreta cada origem; dataset_release fixa os dois artefatos e o conjunto de contratos somente após reconciliação. A view silver_customer_geography liga clientes e UFs daquela publicação e preserva revisões. Uma UF ZZ pode ser sintaticamente válida em Bronze e impedir um release, sem redefinir o contrato cadastral v1. Essa execução local não comprova Delta, produto financeiro ou interface do Friedman.

A [DATA-006](../specs/0010-local-customer-geography-scale.md) reutiliza esse processamento para 300 clientes em três referências, com gerador determinístico e outro arquivo SQLite. Há quatro artefatos RAW, 27 UFs, 900 linhas cadastrais e três releases; os atributos repetidos não representam mudança de perfil ou eventos bancários. A proveniência do produtor fica no relatório; RAW e release mantêm a identidade dos dados e dos contratos de leitura/relacionamento. A retomada ocorre por referência, sem transação única envolvendo o lote inteiro.

A [DATA-007](../specs/0011-databricks-geography-preparation.md) prepara a portabilidade do lote A para quatro tabelas Delta e uma view em bdp_customer_pilot. Reutiliza o transporte CLI existente, mas usa namespace/coorte próprios. RAW pending e reconciliações antes/depois da promoção precedem a gravação do release; presença do release é a barreira da Silver. O plano padrão é offline e vincula snapshot/código/DDL por hash. O protocolo novo foi simulado, sem parser Spark, OAuth ou execução na conta; não é evidência de transação entre tabelas ou isolamento contra outros escritores.

A [DATA-008](../specs/0012-databricks-geography-execution.md) executa esse plano no Databricks Free com OAuth pessoal autorizado: namespace inicialmente sem objetos, quatro tabelas Delta e a view criadas, fontes e release reconciliados, três linhas Silver idênticas ao lote A. O replay repetiu a publicação sem duplicatas e o warehouse inicialmente STOPPED terminou STOPPED. A prova cobre o fluxo normal desse plano; a falha/retomada do protocolo novo permanece simulada. O snapshot IBGE de 10/12/2026 contextualiza o cadastro sintético de 2026-01-31, sem demonstrar geografia histórica.

A [DATA-009](../specs/0013-databricks-scale-preparation.md) estende o carregador com coortes fixas: pilot mantém o A por padrão; scale prepara o B para outro schema, bdp_customer_scale. O DDL e os contratos são reutilizados sem alteração. O B é comparado a uma reconstrução em memória do gerador versionado; suas leituras futuras serão paginadas para manter os limites de resposta. Os três releases são inseridos em um MERGE após todas as fontes reconciliadas, sem transação entre tabelas. Publicação já completa exige reconciliação e dispensa novos MERGEs. Preparação real e fluxo simulado estão comprovados; nenhum OAuth/SQL remoto foi usado nesta extensão. A ordem entre páginas pressupõe um escritor; não oferece snapshot isolado ou benchmark distribuído.

A [DATA-010](../specs/0014-databricks-scale-execution.md) executou o B em workspace.bdp_customer_scale com OAuth pessoal e warehouse Free existentes: quatro tabelas Delta e uma view, quatro RAW, 27 UFs, 900 registros e três releases. A primeira Silver completa e a retomada somente de leitura corresponderam ao snapshot integralmente, com 300 clientes distintos e 300 por referência. A sessão inicial deixou de estar disponível; a retomada teve timeout ao encerrar, seguido de parada REST confirmada STOPPED. São eventos observados, sem prova de retomada de uma carga parcialmente gravada: os releases já estavam publicados antes da interrupção. Namespace A e fixture não receberam SQL nesta entrega; seu conteúdo remoto não foi reauditado. Mantêm-se os limites de isolamento, volume e identidade.

No fixture anterior da DATA-002 no Databricks, os artefatos válidos entram como pending. Após MERGE em RAW e Bronze, a reconciliação confere bytes, hashes e todos os registros; somente então um UPDATE publica as duas revisões. A view desse fixture filtra published. Uma falha antes desse ponto deixa entradas pendentes para retomada, sem transação entre tabelas. A execução real interrompida e retomada demonstrou esse caso naquele fixture. A rotina tem um único executor por schema; não há garantia de isolamento contra outro escritor autorizado. Permissões existentes permitiram criar/carregar estes objetos, mas grants, RLS e identidade de serviço não foram configurados nem testados.

Reprocessamento exige retenção dos originais, contratos, configuração e código necessários. Hash não recupera arquivo perdido; histórico transacional não substitui arquivamento. Prazos de retenção e armazenamento físico permanecem decisões para a primeira ingestão.

## Cinco planos do ambiente para agentes

| Plano | Fundação mínima | Evolução intermediária | Arquitetura avançada |
|---|---|---|---|
| Conhecimento | Documentação, especificação e evidências | Contratos executáveis e documentação gerada | Recuperação especializada de conhecimento governado |
| Procedimentos | Instruções e fluxo de trabalho | Skills recorrentes e referências por domínio | Pacotes transferíveis entre projetos |
| Execução | Um executor, tarefas delimitadas e Python explícito | Branches, worktrees e ambientes próprios | Paralelismo com isolamento e coordenação |
| Ferramentas | Git e comandos existentes | Scripts compartilhados e CLI fina | MCP utilizando os mesmos serviços internos |
| Controle | Escopo, verificação e revisão | CI, hooks testados e restrições por ferramenta | Política administrada e auditoria centralizada |

A classificação indica momento de introdução, não disponibilidade atual. Procedimentos, contexto, especificações, skills e handoff estão detalhados em [desenvolvimento](development.md).

## Reutilização e metadados

A abordagem recomendada é entregar casos concretos e extrair mecanismos comuns. Um framework antecipado acumularia interfaces sem consumidores; somente notebooks e prompts deixariam reprodução e revisão frágeis.

Começar por funções pequenas, type hints e composição. Estruturas tipadas são adequadas para manifestos e resultados. Introduzir Protocol, Strategy ou Adapter quando duas implementações precisarem do mesmo contrato. Factory e Registry exigem seleção real por configuração; classes abstratas e Template Method exigem um ciclo comum estável. Não criar uma hierarquia de classes para representar cada coluna.

O [contrato técnico cadastral](../metadata/customer_reference.v1.json), introduzido na [DATA-003](../specs/0007-customer-contract-quality.md), registra identidade, proprietário, autoria, origem sintética, grão, schema, chave, nulabilidade, sensibilidade, qualidade, dependências, atualização e versão. Licença e unidades estão explicitamente sem atribuição nesse fixture. Descrições financeiras dependem de autoria de negócio.

O JSON é a fonte das regras e dos três campos cadastrais; o módulo específico usa biblioteca padrão, sem adotar JSON Schema ou criar framework genérico. SQLite confere campos e chave física contra o contrato; o carregador Databricks deriva dele os campos e a chave do MERGE, além de conferir os tipos remotos. Os campos técnicos RAW/linhagem e seus relacionamentos continuam nos DDL existentes. A rejeição integral e as mensagens anteriores foram preservadas. Não há gerador de SQL nem contrato de produto financeiro nesta entrega.

## Processamento e orquestração

Identidade de entrada, partições, revisão, resultado e critério de idempotência podem ser contratos comuns. Append, upsert, MERGE, isolamento e publicação atômica dependem da persistência. Não prometer transação envolvendo todas as camadas.

Começar por execução sequencial com dependências explícitas. Quando houver seleção de objetos afetados, validar referências e ciclos antes de executar. SCD2, backfill, concorrência, janelas e dados tardios entram com casos e testes próprios. Não construir scheduler para reproduzir capacidades nativas sem necessidade.

Jobs declarativos podem futuramente utilizar [Declarative Automation Bundles](https://docs.databricks.com/aws/en/dev-tools/bundles/). Aplicação e permissões na conta Free ainda não foram comprovadas.

## Portabilidade e limites

| Tecnologia | Papel possível e impacto |
|---|---|
| Python | Contratos, verificações e preparação local; disponível no ambiente |
| Databricks, Spark e Delta | Processamento e persistência remotos; capacidades específicas exigem evidência na conta |
| DuckDB ou Polars | Execução local quando justificada; não reproduzem todas as garantias distribuídas |
| PostgreSQL | Persistência relacional ou Serving; migração de SQL, autorização e operação |
| Fabric | Outra plataforma; identidade, recursos e custo precisam de estudo próprio |
| dbt | Transformações e dependências SQL; não substitui captura RAW ou infraestrutura |
| Airflow ou Dagster | Orquestração quando o fluxo justificar operação adicional |
| Docker | Empacotamento ou isolamento quando houver necessidade concreta |
| Object storage | Artefatos e retenção; provedor e permissões ainda não definidos |

Contratos e verificações devem evitar dependências operacionais desnecessárias. SQL, tipos, transações, identidade e custos não se tornam portáveis apenas por existir um Adapter.

A [Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) tem cotas, restrições de rede e pode suspender compute. Planejar lotes pequenos e execução remota sob demanda. Atendimento com o computador desligado é um requisito futuro, não uma capacidade comprovada.

## Decisões técnicas pendentes

| Decisão | Evidência necessária antes de implementar |
|---|---|
| Bootstrap e dependências | Separação local/remoto e problema que cada dependência resolve |
| Segunda ferramenta de agente | Superfície, versão, descoberta de instruções e controles |
| Armazenamento e retenção RAW | Tamanho, reprodução, acesso e custo |
| Recurso remoto declarativo | Suporte, permissões e execução na conta |
| Contrato inicial de dados | Requisito de negócio recebido e aprovado |
| Identidade e Serving | Privilégio mínimo, renovação e testes negativos |

Decisões aprovadas com trade-offs duradouros poderão ganhar ADRs. A extração de uma infraestrutura genérica para outro projeto depende de uso demonstrado nesta plataforma.
