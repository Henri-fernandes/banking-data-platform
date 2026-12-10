# Banking Data Platform

Plataforma independente de Engenharia de Dados para preparar, verificar e disponibilizar produtos de dados ao [Friedman](https://github.com/Henri-fernandes/banking-analytics-assistan-friedman) e, futuramente, a outros consumidores.

O projeto também será usado para desenvolver e avaliar procedimentos de engenharia assistida por agentes. Mecanismos reutilizáveis serão extraídos de necessidades observadas nos pipelines.

## Estado da entrega

Em 02/12/2026, a fundação documental FND-01 foi commitada e enviada com autorizações do responsável no [commit 6bb943f](https://github.com/Henri-fernandes/banking-data-platform/commit/6bb943f5fd0ef9a2016d5c62ce83b65763f8b5d0). O bootstrap da FND-002 foi integrado à main em 09/12/2026 pelo [PR #1](https://github.com/Henri-fernandes/banking-data-platform/pull/1), merge f4c72dc. A FND-003 foi integrada pelo [PR #2](https://github.com/Henri-fernandes/banking-data-platform/pull/2), merge a457005, com verificador compartilhado e CI Windows. O verificador teve 18 testes aprovados e um ignorado no Windows local; a [execução na main](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48428267490) aprovou os 19 testes, sem skips, com CPython 3.12.10. Ainda não há pacote de aplicação, pipeline, tabela persistida ou integração com o Friedman implementados neste repositório.

Uma prova anterior demonstrou leitura externa parametrizada no Databricks Free Edition com OAuth pessoal. Ela não comprova identidade de serviço, segregação por visitante ou operação com o computador do autor desligado. O [diagnóstico do ambiente](docs/evidence/2026-12-02-environment.md) registra o alcance dessa evidência.

## Por onde começar

| Necessidade | Documento |
|---|---|
| Trabalhar neste repositório como agente | [AGENTS.md](AGENTS.md) |
| Entender responsabilidades, camadas e alternativas | [Arquitetura](docs/architecture.md) |
| Preparar uma demanda, verificar e produzir handoff | [Desenvolvimento](docs/development.md) |
| Consultar a entrega documental publicada | [FND-001: fundação documental](specs/0001-foundation.md) |
| Consultar o contrato e as evidências do bootstrap integrado | [FND-002: bootstrap local](specs/0002-local-bootstrap.md) |
| Consultar o contrato e as evidências de verificação e CI | [FND-003: verificação compartilhada e CI](specs/0003-verification-ci.md) |
| Consultar o estado e as evidências das skills do projeto | [FND-004: procedimentos do projeto como skills](specs/0004-project-skills.md) |
| Consultar o plano aprovado e sua execução | [Plano das skills do projeto](docs/superpowers/plans/2026-12-09-project-skills.md) |
| Especificar uma demanda ou verificar uma entrega | [bdp-spec](.agents/skills/bdp-spec/SKILL.md) e [bdp-verify](.agents/skills/bdp-verify/SKILL.md) |
| Consultar as tarefas aprovadas e o registro da FND-003 | [Plano de verificação e CI](docs/superpowers/plans/2026-12-09-verification-ci.md) |
| Consultar os passos e o registro de execução | [Plano do bootstrap](docs/superpowers/plans/2026-12-03-local-bootstrap.md) |
| Distinguir ferramentas disponíveis de capacidades verificadas | [Evidência do ambiente](docs/evidence/2026-12-02-environment.md) |

## Direção do projeto

O responsável de negócio e a frente Friedman definem requisitos financeiros e de consumo. A plataforma implementa a engenharia e publica contratos explícitos, sem dependência de diretórios ou código interno do consumidor.

A referência de dados é `Fontes → RAW → BRONZE → SILVER → GOLD → SERVING`. Essa arquitetura está planejada; Serving pode ser uma interface sobre Gold, sem cópia física adicional.

O ambiente utiliza Python local e Databricks Free Edition. As duas skills do projeto estão escritas, conferidas estruturalmente e reconhecidas no catálogo fornecido pelo Codex nesta conversa. Foram usadas de forma assistida para revisar a especificação e executar a verificação local; menções literais e os cenários restantes de seleção automática continuam pendentes. Processamento de dados permanece planejado. O bootstrap e o verificador usam somente a biblioteca padrão; não instalam o projeto, pip ou outros pacotes. O workflow de CI passou no PR #2 e após seu merge na main; disparo manual ainda não foi exercitado.

## Conferir o ambiente local

No Windows, a partir da raiz do repositório:

```powershell
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em um checkout sem .venv, com CPython 3.12.10 já disponível:

```powershell
py -3.12 -B scripts/bootstrap.py create
```

O launcher pode selecionar outro patch; o script recusa versões diferentes da exigida em [pyproject.toml](pyproject.toml). create reutiliza um ambiente válido, sem modificar seu conteúdo; recusa um destino existente incompatível. Um ambiente novo é criado sem pip. A operação deve ter um único executor por checkout. verify exige o Python da .venv deste checkout, confere o ambiente e executa a suíte; falha se nenhum teste for encontrado ou se todos forem ignorados. Skips parciais aparecem no resultado. Para conferir apenas o ambiente, use `.\.venv\Scripts\python.exe -B scripts/bootstrap.py check`. Detalhes e limites estão em [desenvolvimento](docs/development.md#bootstrap-local).

## Arquivos locais

`.local/` armazena contexto privado; `.venv/` contém o ambiente Python local. Ambos estão ignorados pelo Git. A documentação pública deve permitir continuidade sem acesso a esses diretórios. As condições de escopo, custo e autorização estão em [AGENTS.md](AGENTS.md#condições-operacionais).
