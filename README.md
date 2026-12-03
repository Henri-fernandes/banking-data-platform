# Banking Data Platform

Plataforma independente de Engenharia de Dados para preparar, verificar e disponibilizar produtos de dados ao [Friedman](https://github.com/Henri-fernandes/banking-analytics-assistan-friedman) e, futuramente, a outros consumidores.

O projeto também será usado para desenvolver e avaliar procedimentos de engenharia assistida por agentes. Mecanismos reutilizáveis serão extraídos de necessidades observadas nos pipelines.

## Estado da entrega

Em 02/12/2026, a entrega FND-01 contém somente documentação, criada com autorização do responsável e pendente de sua revisão final. Não há pacote Python, pipeline, tabela persistida, CI ou integração com o Friedman implementados neste repositório.

Uma prova anterior demonstrou leitura externa parametrizada no Databricks Free Edition com OAuth pessoal. Ela não comprova identidade de serviço, segregação por visitante ou operação com o computador do autor desligado. O [diagnóstico do ambiente](docs/evidence/2026-12-02-environment.md) registra o alcance dessa evidência.

## Por onde começar

| Necessidade | Documento |
|---|---|
| Trabalhar neste repositório como agente | [AGENTS.md](AGENTS.md) |
| Entender responsabilidades, camadas e alternativas | [Arquitetura](docs/architecture.md) |
| Preparar uma demanda, verificar e produzir handoff | [Desenvolvimento](docs/development.md) |
| Revisar a entrega documental autorizada | [FND-001: fundação documental](specs/0001-foundation.md) |
| Distinguir ferramentas disponíveis de capacidades verificadas | [Evidência do ambiente](docs/evidence/2026-12-02-environment.md) |

## Direção do projeto

O responsável de negócio e a frente Friedman definem requisitos financeiros e de consumo. A plataforma implementa a engenharia e publica contratos explícitos, sem dependência de diretórios ou código interno do consumidor.

A referência de dados é `Fontes → RAW → BRONZE → SILVER → GOLD → SERVING`. Essa arquitetura está planejada; Serving pode ser uma interface sobre Gold, sem cópia física adicional.

O ambiente existente utiliza Python local e Databricks Free Edition. Dependências, bootstrap, skills do projeto e automações serão entregas posteriores. Não há comando de instalação ou execução de produto nesta etapa.

## Arquivos locais

`.local/` armazena contexto privado; `.venv/` contém o ambiente Python local. Ambos estão ignorados pelo Git. A documentação pública deve permitir continuidade sem acesso a esses diretórios. As condições de escopo, custo e autorização estão em [AGENTS.md](AGENTS.md#condições-operacionais).
