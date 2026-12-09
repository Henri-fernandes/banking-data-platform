# Banking Data Platform

Plataforma independente de Engenharia de Dados para preparar, verificar e disponibilizar produtos de dados ao [Friedman](https://github.com/Henri-fernandes/banking-analytics-assistan-friedman) e, futuramente, a outros consumidores.

O projeto também será usado para desenvolver e avaliar procedimentos de engenharia assistida por agentes. Mecanismos reutilizáveis serão extraídos de necessidades observadas nos pipelines.

## Estado da entrega

Em 02/12/2026, a fundação documental FND-01 foi commitada e enviada com autorizações do responsável no [commit 6bb943f](https://github.com/Henri-fernandes/banking-data-platform/commit/6bb943f5fd0ef9a2016d5c62ce83b65763f8b5d0). O bootstrap da FND-002 foi implementado em 03/12/2026 e revalidado no Windows em 09/12/2026. As evidências e limitações estão na especificação. Ainda não há pacote de aplicação, pipeline, tabela persistida, CI ou integração com o Friedman implementados neste repositório.

Uma prova anterior demonstrou leitura externa parametrizada no Databricks Free Edition com OAuth pessoal. Ela não comprova identidade de serviço, segregação por visitante ou operação com o computador do autor desligado. O [diagnóstico do ambiente](docs/evidence/2026-12-02-environment.md) registra o alcance dessa evidência.

## Por onde começar

| Necessidade | Documento |
|---|---|
| Trabalhar neste repositório como agente | [AGENTS.md](AGENTS.md) |
| Entender responsabilidades, camadas e alternativas | [Arquitetura](docs/architecture.md) |
| Preparar uma demanda, verificar e produzir handoff | [Desenvolvimento](docs/development.md) |
| Consultar a entrega documental publicada | [FND-001: fundação documental](specs/0001-foundation.md) |
| Consultar a especificação aprovada do próximo incremento | [FND-002: bootstrap local](specs/0002-local-bootstrap.md) |
| Consultar os passos e o registro de execução | [Plano do bootstrap](docs/superpowers/plans/2026-12-03-local-bootstrap.md) |
| Distinguir ferramentas disponíveis de capacidades verificadas | [Evidência do ambiente](docs/evidence/2026-12-02-environment.md) |

## Direção do projeto

O responsável de negócio e a frente Friedman definem requisitos financeiros e de consumo. A plataforma implementa a engenharia e publica contratos explícitos, sem dependência de diretórios ou código interno do consumidor.

A referência de dados é `Fontes → RAW → BRONZE → SILVER → GOLD → SERVING`. Essa arquitetura está planejada; Serving pode ser uma interface sobre Gold, sem cópia física adicional.

O ambiente utiliza Python local e Databricks Free Edition. Skills do projeto, CI e processamento de dados permanecem planejados. O bootstrap usa somente a biblioteca padrão; não instala o projeto, pip ou outros pacotes.

## Conferir o ambiente local

No Windows, a partir da raiz do repositório:

```powershell
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Em um checkout sem .venv, com CPython 3.12.10 já disponível:

```powershell
py -3.12 -B scripts/bootstrap.py create
```

O launcher pode selecionar outro patch; o script recusa versões diferentes da exigida em [pyproject.toml](pyproject.toml). create reutiliza um ambiente válido, sem modificar seu conteúdo; recusa um destino existente incompatível. Um ambiente novo é criado sem pip. A operação deve ter um único executor por checkout. Detalhes e limites estão em [desenvolvimento](docs/development.md#bootstrap-local).

## Arquivos locais

`.local/` armazena contexto privado; `.venv/` contém o ambiente Python local. Ambos estão ignorados pelo Git. A documentação pública deve permitir continuidade sem acesso a esses diretórios. As condições de escopo, custo e autorização estão em [AGENTS.md](AGENTS.md#condições-operacionais).
