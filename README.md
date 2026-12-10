# Banking Data Platform

Plataforma independente de Engenharia de Dados para preparar, verificar e disponibilizar produtos de dados ao [Friedman](https://github.com/Henri-fernandes/banking-analytics-assistan-friedman) e, futuramente, a outros consumidores.

O projeto também será usado para desenvolver e avaliar procedimentos de engenharia assistida por agentes. Mecanismos reutilizáveis serão extraídos de necessidades observadas nos pipelines.

## Estado da entrega

Fundação, bootstrap, verificação e skills foram integrados nos [PRs #1](https://github.com/Henri-fernandes/banking-data-platform/pull/1), [#2](https://github.com/Henri-fernandes/banking-data-platform/pull/2) e [#3](https://github.com/Henri-fernandes/banking-data-platform/pull/3). As limitações de descoberta e uso das skills estão na FND-004.

O primeiro lote de dados é um fixture cadastral sintético com três clientes: duas tabelas SQLite reais e uma view, bytes de origem preservados, revisão e publicação verificadas. O DDL equivalente de estrutura para Databricks está preparado, sem execução na conta. Não há geração de contratos, regras financeiras ou integração com o Friedman nesta entrega.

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
| Consultar o primeiro modelo e as tabelas técnicas | [DATA-001: lote cadastral](specs/0005-customer-fixture-tables.md) |
| Consultar o plano aprovado e sua execução | [Plano das skills do projeto](docs/superpowers/plans/2026-12-09-project-skills.md) |
| Especificar uma demanda ou verificar uma entrega | [bdp-spec](.agents/skills/bdp-spec/SKILL.md) e [bdp-verify](.agents/skills/bdp-verify/SKILL.md) |
| Consultar as tarefas aprovadas e o registro da FND-003 | [Plano de verificação e CI](docs/superpowers/plans/2026-12-09-verification-ci.md) |
| Consultar os passos e o registro de execução | [Plano do bootstrap](docs/superpowers/plans/2026-12-03-local-bootstrap.md) |
| Distinguir ferramentas disponíveis de capacidades verificadas | [Evidência do ambiente](docs/evidence/2026-12-02-environment.md) |

## Direção do projeto

O responsável de negócio e a frente Friedman definem requisitos financeiros e de consumo. A plataforma implementa a engenharia e publica contratos explícitos, sem dependência de diretórios ou código interno do consumidor.

A referência de dados é `Fontes → RAW → BRONZE → SILVER → GOLD → SERVING`. Essa arquitetura está planejada; Serving pode ser uma interface sobre Gold, sem cópia física adicional.

O ambiente utiliza Python local e Databricks Free Edition. As duas skills estão escritas, descobertas e usadas de forma assistida; os cenários restantes de roteamento continuam pendentes. O lote cadastral local, bootstrap e verificador usam somente a biblioteca padrão. O workflow de CI executa a mesma suíte; disparo manual ainda não foi exercitado.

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

## Criar e consultar as primeiras tabelas

Na raiz do projeto, depois do bootstrap:

```powershell
.\.venv\Scripts\python.exe -B scripts/customer_fixture.py
.\.venv\Scripts\python.exe -B scripts/customer_fixture.py --input fixtures/customer_reference/2026-01-31_v2.csv
```

O banco é artifacts/customer_fixture.sqlite3, ignorado pelo Git. Repetir o comando não duplica linhas. A v2 corrige a UF de DEMO-003 e mantém o histórico: dois artefatos, seis linhas Bronze e três na view atual. O arquivo 2026-01-31_invalid.csv demonstra rejeição, retornando 1 e preservando os clientes já publicados.

Objetos: raw_artifact, bronze_customer_reference e a view bronze_customer_current. O [DDL local](sql/local/001_customer_fixture.sql) é executado pelo carregador. O [DDL Databricks](sql/databricks/001_customer_fixture.sql) é preparação para o catálogo escolhido na conta; não foi executado nem conectado ao Friedman.

## Arquivos locais

`.local/` armazena contexto privado; `.venv/` contém o ambiente Python local. Ambos estão ignorados pelo Git. A documentação pública deve permitir continuidade sem acesso a esses diretórios. As condições de escopo, custo e autorização estão em [AGENTS.md](AGENTS.md#condições-operacionais).
