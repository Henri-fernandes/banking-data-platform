# Banking Data Platform

Plataforma independente de Engenharia de Dados para preparar, verificar e disponibilizar produtos de dados ao [Friedman](https://github.com/Henri-fernandes/banking-analytics-assistan-friedman) e, futuramente, a outros consumidores.

O projeto também será usado para desenvolver e avaliar procedimentos de engenharia assistida por agentes. Mecanismos reutilizáveis serão extraídos de necessidades observadas nos pipelines.

## Estado da entrega

O lote de boletos de cobrança está publicado no Databricks Free, com seis boletos sintéticos, oito eventos e quatro liquidações. [Publicação e verificação](specs/0051-boletos-cobranca.md#publicação-no-databricks-free)

O lote Pix transacional está publicado no Databricks Free, com oito transferências sintéticas, dez eventos de processamento e três devoluções. [Publicação e verificação](specs/0050-pix-transacional.md#publicação-no-databricks-free)

O lote de consórcios de varejo está publicado no Databricks Free, com dois grupos, seis cotas, quatro assembleias e quatro contemplações sintéticas. [Publicação e verificação](specs/0049-consorcios-varejo.md#publicação-no-databricks-free)

O lote de seguros de varejo está publicado no Databricks Free, com dois produtos, seis apólices e cinco avisos de sinistro sintéticos. [Publicação e verificação](specs/0048-seguros-varejo.md#publicação-no-databricks-free)

O lote de investimentos de varejo está publicado no Databricks Free, com dois produtos de CDB, seis aplicações e cinco resgates sintéticos. [Publicação e verificação](specs/0047-investimentos-varejo.md#publicação-no-databricks-free)

O lote de cartões de débito está publicado no Databricks Free, com três cartões, 12 transações e cinco eventos vinculados às contas e aos titulares de origem. [Publicação e verificação](specs/0046-cartoes-debito.md#publicação-no-databricks-free) · [Catálogo de objetos](docs/catalogo-tabelas.html)

O [catálogo da Gold](docs/catalogo-gold.md) reúne os 19 objetos publicados, com grãos, chaves, volumes e um kit SQL para consulta de contas, crédito, mercado e tesouraria.

O modelo de contas usa dois grãos, conta e vínculo entre conta e cliente. Os objetos mensais do piloto foram retirados do Databricks. [Evidência da retirada](specs/0030-retirada-piloto-mensal.md)

A rede cadastral está publicada no Databricks Free, com três regionais, quatro filiais e três vínculos com contas. [Publicação e verificação](specs/0042-rede-cadastral.md#publicação-por-notebook-serverless)

O cadastro de quatro canais e os vínculos com 12 movimentos e 12 propostas estão publicados na Silver. [Publicação e verificação](specs/0043-canais-atendimento.md#publicação-no-databricks-free)

O cadastro de contas e titularidade está publicado no Databricks Free. `silver.cadastro.conta` contém três contas sintéticas e `silver.cadastro.conta_titular` contém quatro vínculos, incluindo os dois titulares da conta `CTA-002`. A carga conferiu produtos e clientes da publicação de 31/03/2026. [Evidência da publicação](specs/0025-contas-databricks.md)

A Gold oferece `gold.contas.dm_conta`, com três contas e seus produtos, e `gold.contas.conta_titular`, com quatro vínculos entre conta e cliente. As views foram publicadas no Databricks Free e conferidas com a Silver. [Evidência da publicação](specs/0031-gold-cadastro-contas.md)

As views `gold.cadastro.dm_cliente` e `gold.cadastro.dm_produto` estão publicadas no Databricks Free, com 300 clientes em 27 UFs e dois produtos. A validação confirmou as referências dos quatro vínculos de titularidade e das três contas. [Evidência da publicação](specs/0032-gold-cliente-produto.md)

A view `gold.contas.ft_movimento` está publicada no Databricks Free com 12 movimentos sintéticos, uma linha por evento e linhagem até o CSV original. As três tabelas de origem e o fato foram reconciliados com o lote SQLite. [Evidência da publicação de movimentos](specs/0033-movimentos-conta.md)

O lote de crédito está publicado no Databricks Free em `gold.credito`, com duas modalidades, seis contratos, 18 parcelas e 12 pagamentos sintéticos. As nove tabelas de origem e as quatro views foram reconciliadas com o SQLite. [Evidência da publicação de crédito](specs/0034-base-credito.md)

O segundo lote em `gold.credito` disponibiliza seis garantias, quatro renegociações e 12 ações de cobrança sintéticas. Os três tipos de garantia estão em `silver.credito.tipo_garantia`. [Evidência do segundo lote de crédito](specs/0035-eventos-credito.md)

A originação de crédito está publicada no Databricks Free, com 12 propostas sintéticas, 13 decisões registradas e seis vínculos com contratos. [Publicação e verificação](specs/0040-originacao-credito.md#publicação-por-notebook-serverless)

O lote de recebimentos está publicado no Databricks Free, com 10 recebimentos sintéticos e 12 alocações conciliados com os pagamentos por parcela. [Publicação e verificação](specs/0041-recebimentos-credito.md#publicação-por-notebook-serverless)

Os três meios de pagamento e seus vínculos com os dez recebimentos estão publicados em `silver.credito`. [Publicação e verificação](specs/0044-meios-recebimento.md#publicação-no-databricks-free)

Quatro estornos sintéticos e três motivos estão publicados em `silver.credito`, com vínculo aos recebimentos de origem. [Publicação e verificação](specs/0045-estornos-credito.md#publicação-no-databricks-free)

`gold.mercado` está publicado no Databricks Free com quatro séries públicas do Banco Central, 244 cotações de câmbio e 303 observações de juros de janeiro a junho de 2026. [Evidência da publicação de mercado](specs/0036-referencias-mercado.md)

O lote de tesouraria disponibiliza quatro instrumentos, duas carteiras e dez posições sintéticas em `gold.mercado`. As 16 operações estão em `silver.mercado.operacao`. [Evidência de tesouraria](specs/0037-tesouraria.md)

O cadastro de produtos e a primeira dimensão da Gold estão publicados no Databricks Free. `silver.cadastro.produto` contém conta corrente e poupança sintéticas. `gold.auxiliar.dm_data` foi publicado inicialmente com 90 dias e passou a cobrir os 181 dias de janeiro a junho de 2026 no lote de crédito. [Publicação inicial](specs/0023-produtos-databricks.md) · [Extensão do calendário](specs/0034-base-credito.md)

O lote B já está publicado no Databricks com nomes em português, em catálogos por camada: raw, bronze e silver. São quatro tabelas Delta e uma view, 900 registros/300 clientes em três referências, com carga e replay reconciliados. Consulte o [guia do layout publicado](docs/layer-domain-migration.md) e o [kit de três SELECTs](sql/databricks/005_layer_domain_queries.sql). A [DATA-016](specs/0020-layer-domain-execution.md) registra a prova real e o encerramento do warehouse Free em STOPPED.

Fundação, bootstrap, verificação e skills foram integrados nos [PRs #1](https://github.com/Henri-fernandes/banking-data-platform/pull/1), [#2](https://github.com/Henri-fernandes/banking-data-platform/pull/2) e [#3](https://github.com/Henri-fernandes/banking-data-platform/pull/3). As limitações de descoberta e uso das skills estão na FND-004.

O primeiro lote de dados é um fixture cadastral sintético com três clientes, executado em SQLite e no Databricks Free: duas tabelas e uma view em cada ambiente, bytes de origem preservados, revisão, rejeição e publicação verificadas. A [DATA-002](specs/0006-databricks-customer-fixture.md) registra o alcance remoto. A [DATA-003](specs/0007-customer-contract-quality.md) centraliza o contrato técnico e acrescenta relatórios de qualidade. Regras financeiras e integração com o Friedman continuam planejadas.

A [DATA-004](specs/0008-related-customer-base.md) propôs relacionar esses três clientes a um snapshot público de UFs do IBGE e, depois, testar 300 clientes em três referências. O primeiro lote foi implementado localmente na [DATA-005](specs/0009-local-customer-geography.md): quatro tabelas SQLite e uma view, 27 UFs, três clientes e uma publicação reconciliada. A [DATA-006](specs/0010-local-customer-geography-scale.md) amplia a simulação local para 300 clientes e 900 registros históricos.

A [DATA-007](specs/0011-databricks-geography-preparation.md) prepara o lote A para Databricks: DDL, plano local e carregador testado por simulação. O modo padrão apenas gera o plano; execução na conta e novos objetos dependem de autorização específica.

A [DATA-008](specs/0012-databricks-geography-execution.md) executou o lote A em workspace.bdp_customer_pilot: quatro tabelas Delta, uma view, 27 UFs, três clientes e um release. Carga e replay foram reconciliados com o snapshot local, sem duplicatas; o warehouse Free existente terminou STOPPED. O acesso usou OAuth pessoal autorizado, sem configurar segregação de acesso ou identidade de serviço.

A [DATA-009](specs/0013-databricks-scale-preparation.md) prepara o lote B para workspace.bdp_customer_scale, com leituras paginadas e arquivos próprios. A [DATA-010](specs/0014-databricks-scale-execution.md) concluiu a carga e a reconciliação reais na conta Free: 300 clientes em três referências, totalizando 900 registros e três releases. A retomada conferiu o mesmo conteúdo sem MERGE/UPDATE. O encerramento inicial excedeu o prazo; uma nova solicitação confirmou STOPPED e o relatório final foi salvo.

Uma prova anterior demonstrou leitura externa parametrizada no Databricks Free Edition com OAuth pessoal. Ela não comprova identidade de serviço, segregação por visitante ou operação com o computador do autor desligado. O [diagnóstico do ambiente](docs/evidence/2026-12-02-environment.md) registra o alcance dessa evidência.

Para consultar os nomes anteriores dos lotes preservados, consulte o [guia de clientes e UFs](docs/customer-geography.md) e o [kit de quatro SELECTs](sql/databricks/003_customer_geography_queries.sql) da DATA-011. A validação desse kit foi local; as evidências dessas cargas reais permanecem nas DATA-008/010.

O padrão aprovado usa catálogos por camada, schemas por domínio e nomes de negócio em português, como bronze.cadastro.cliente e silver.cadastro.cliente_uf. A [decisão de organização e nomes](docs/decisions/0001-layer-catalog-naming.md) contém o mapeamento e as fases da migração. Esses destinos B foram publicados em paralelo, preservando os objetos atuais e seus consumidores.

A [DATA-013](specs/0017-catalog-capability-inspection.md) criou inicialmente o catálogo raw por SQL em 14/12/2026, após recusa da tentativa REST. A API confirmou o novo catálogo e o warehouse terminou STOPPED; os demais recursos ficaram para a execução posterior da DATA-016.

A [DATA-014](specs/0018-layer-domain-ddl-preparation.md) preparou o [DDL em português](sql/databricks/004_customer_geography_layer_domain.sql) das quatro tabelas e uma view. Tipos/nulabilidade e SELECT traduzido foram conferidos localmente; a execução real posterior está na DATA-016.

A [DATA-015](specs/0019-layer-domain-loader-preparation.md) preparou o plano e o carregador, com mapeamento executável e testes de transporte simulado/SQLite. O modo padrão continua offline: `.\.venv\Scripts\python.exe -B scripts/databricks_layer_domain.py`. A DATA-016 executou o plano autorizado e publicou o layout; a preparação e os testes simulados mantêm suas evidências próprias.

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
| Consultar a carga Delta e a evidência na conta Free | [DATA-002: carga no Databricks](specs/0006-databricks-customer-fixture.md) |
| Consultar as regras executáveis e os relatórios do cadastro | [DATA-003: contrato e qualidade](specs/0007-customer-contract-quality.md) |
| Consultar a proposta de fontes, volume e tabelas relacionadas | [DATA-004: expansão cadastral](specs/0008-related-customer-base.md) |
| Executar o primeiro relacionamento local com UFs públicas | [DATA-005: lote A local](specs/0009-local-customer-geography.md) |
| Executar os 300 clientes em três referências, sem rede | [DATA-006: lote B local](specs/0010-local-customer-geography-scale.md) |
| Revisar o plano Databricks do lote A | [DATA-007: preparação remota](specs/0011-databricks-geography-preparation.md) |
| Consultar a execução real do relacionamento no Databricks | [DATA-008: lote A remoto](specs/0012-databricks-geography-execution.md) |
| Preparar os 300 clientes para Databricks, sem acessar a conta | [DATA-009: plano do lote B](specs/0013-databricks-scale-preparation.md) |
| Consultar a execução autorizada dos 900 registros no Databricks | [DATA-010: lote B remoto](specs/0014-databricks-scale-execution.md) |
| Explorar os dados e entender suas colunas/relações | [Guia de clientes e UFs](docs/customer-geography.md) |
| Definir nomes e preparar a migração por camada/domínio | [Decisão de organização e nomenclatura](docs/decisions/0001-layer-catalog-naming.md) |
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

Objetos: raw_artifact, bronze_customer_reference e a view bronze_customer_current. O [DDL local](sql/local/001_customer_fixture.sql) é executado pelo carregador. O [DDL Databricks](sql/databricks/001_customer_fixture.sql) é usado pelo carregador remoto, sem conexão com o Friedman.

Para completar o snapshot local exigido pela carga remota, execute também:

```powershell
.\.venv\Scripts\python.exe -B scripts/customer_fixture.py --input fixtures/customer_reference/2026-01-31_invalid.csv
```

Esse comando retorna 1 pela rejeição esperada. O snapshot completo contém três artefatos, seis linhas históricas e três atuais. O carregador remoto recusa qualquer lote diferente, inclusive se faltarem as revisões anteriores ou o caso rejeitado.

O [contrato versionado](metadata/customer_reference.v1.json) define os três campos, tipos, chave e regras de formato já usados. Os dois carregadores usam a mesma validação. No fluxo local, cada carga concluída ou rejeitada salva o último resumo em artifacts/customer_fixture.quality.json; com --database personalizado, o relatório fica ao lado do banco, com extensão .quality.json. A saída JSON também contém quality, incluindo versão/hash do contrato, contagens e primeiro motivo de rejeição.

| Artefato | Recebidos | Publicados em Bronze | Rejeitados |
|---|---:|---:|---:|
| v1 | 3 | 3 | 0 |
| v2 | 3 | 3 | 0 |
| invalid | 2 | 0 | 2 |

Rejeição é por arquivo inteiro. Um replay válido continua informando três publicados associados ao artefato, mesmo sem inserir novas linhas. Erro de decodificação/CSV deixa as contagens desconhecidas como null. Falha ao salvar o relatório retorna erro e preserva o relatório anterior; dados já commitados permanecem gravados e o replay pode recuperar o relatório.

Com OAuth pessoal e criação dos objetos autorizados, use um CLI Databricks já instalado, sem instalar pacotes Python:

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_customer_fixture.py --cli 'C:\caminho\databricks.exe' --profile BANKING_DATA_PLATFORM --host 'https://<workspace>.cloud.databricks.com' --warehouse '<warehouse-id>'
```

O destino é o catálogo atual do warehouse, schema bdp_fixture. A rotina confere o perfil e os objetos existentes, carrega o lote e repete a carga; publica após reconciliar os dados e confirma a parada se encontrou o warehouse inicialmente parado. O relatório fica em artifacts/databricks_customer_fixture_report.json, ignorado pelo Git. Não executar concorrente com outra carga neste schema.

Na versão DATA-003, o relatório remoto também recebe quality por artefato e totais após a publicação/replay. Essa inclusão foi testada localmente com transporte simulado; não houve nova execução na conta nesta entrega. A evidência remota da DATA-002 e seu relatório anterior permanecem preservados.

No editor SQL do Databricks, selecione o catálogo do relatório e consulte:

```sql
SELECT * FROM bdp_fixture.bronze_customer_current ORDER BY customer_id;
SELECT revision, status, row_count FROM bdp_fixture.raw_artifact ORDER BY revision;
```

## Relacionar clientes e UFs no piloto local

```powershell
.\.venv\Scripts\python.exe -B scripts/customer_geography.py
```

Na primeira execução, captura as UFs da API pública do IBGE; nas seguintes, usa artifacts/ibge_states_capture.json para repetir sem rede. --refresh-states solicita captura nova e só substitui um cache compatível depois de validar o conteúdo. O padrão usa o CSV v2, referência técnica 31/01/2026, e grava um banco próprio em artifacts/customer_geography_pilot.sqlite3. O cadastro anterior e a conta Databricks permanecem separados desse piloto.

O relatório artifacts/customer_geography_pilot.quality.json inclui o estágio Bronze, a publicação Silver, o release atual e seus três clientes. Exemplo real validado: DEMO-001 → SP → São Paulo; DEMO-002 e DEMO-003 → RJ → Rio de Janeiro. O catálogo de UFs é identificado pela data da captura, sem alegar histórico territorial de janeiro. Banco, cache e relatórios estão ignorados pelo Git.

Para consultar o banco com uma ferramenta SQLite existente:

```sql
SELECT customer_id, state_code, state_name, region_name
FROM silver_customer_geography
WHERE release_id = (
    SELECT release_id FROM dataset_release
    WHERE reference_date = '2026-01-31' ORDER BY revision DESC LIMIT 1
)
ORDER BY customer_id;
```

--database, --customers, --reference-date e --states-snapshot permitem ensaios locais. Os caminhos de banco, entradas e relatório precisam ser distintos; cache/relatório de outro formato e banco de outra aplicação são recusados. Uma UF inexistente pode passar pelo formato CSV e entrar em Bronze, mas impede a publicação relacionada. Releases anteriores continuam disponíveis; a view contém histórico, e a consulta acima seleciona a revisão atual.

## Executar o lote de 300 clientes

Com o snapshot de UFs já disponível pelo lote A:

```powershell
.\.venv\Scripts\python.exe -B scripts/customer_geography_scale.py
```

O lote B usa artifacts/customer_geography_scale_pilot.sqlite3, separado do A, e não consulta a rede. Gera 300 clientes nas referências 31/01, 28/02 e 31/03/2026: 900 registros Bronze/Silver, três publicações e 300 clientes distintos. Os três cadastros originais são preservados; os demais seguem o [gerador versionado](metadata/customer_geography_scale.v1.json). Os atributos são iguais nas três datas: trata-se de uma simulação para testar referências, sem eventos ou comportamento comercial.

O relatório artifacts/customer_geography_scale_pilot.quality.json resume contagens, releases e hashes de configuração/código/semente. Os CSV gerados ficam preservados em RAW no banco. Repetir o comando mantém as mesmas publicações. Se houver falha no meio do lote, as referências concluídas permanecem gravadas; a repetição com o mesmo snapshot retoma as restantes. O relatório de lote só é substituído após concluir as três referências.

```sql
SELECT reference_date, COUNT(*) AS registros,
       COUNT(DISTINCT customer_id) AS clientes
FROM silver_customer_geography
GROUP BY reference_date
ORDER BY reference_date;
```

O resultado validado é 300 registros e 300 clientes em cada data. --database e --states-snapshot permitem escolher arquivos próprios; o cache é obrigatório e bancos de outro lote são recusados. Se o snapshot mudar depois da primeira publicação, use o snapshot original para replay ou outro banco para uma nova simulação. O lote A não é alterado pelo B.

## Preparar o lote A para Databricks

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_customer_geography.py
```

O comando valida somente leitura o banco A e salva artifacts/databricks_customer_geography_plan.json, sem CLI/OAuth ou consulta à conta. O plano identifica `workspace.bdp_customer_pilot`, quatro tabelas Delta e uma view, com dois artefatos RAW, 27 UFs, três clientes e um release. A DATA-007 verificou a preparação e simulou o transporte; a execução real posterior da DATA-008 confirmou a carga e o replay desse mesmo plano.

Após autorização específica, o modo de execução exige --execute, --profile, --host, --warehouse e --expected-plan-sha256 igual ao plano reconstruído; --cli indica o executável existente, sem instalação. O hash muda se código, DDL, catálogo ou snapshot mudar. O modo padrão --cohort pilot continua restrito ao A; o B exige --cohort scale. Instruções e limites estão nas DATA-007/009; a flag de execução não substitui a autorização.

Para consultar o relacionamento já materializado no Databricks, com uma identidade autorizada:

```sql
SELECT reference_date, customer_id, customer_type, state_code, state_name, region_name
FROM workspace.bdp_customer_pilot.silver_customer_geography
ORDER BY customer_id;
```

O resultado reconciliado contém DEMO-001/PF/SP, DEMO-002/PJ/RJ e DEMO-003/PF/RJ. A referência cadastral é 2026-01-31; a geografia usa o snapshot IBGE capturado em 10/12/2026, sem alegar histórico geográfico naquela referência.

## Preparar os 300 clientes para Databricks

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_customer_geography.py --cohort scale
```

O comando lê somente o SQLite B e salva artifacts/databricks_customer_geography_scale_plan.json, sem OAuth/rede. O plano inclui quatro tabelas Delta e uma view em workspace.bdp_customer_scale: quatro RAW, 27 UFs, 900 registros cadastrais, três releases e 900 linhas Silver, com 300 clientes distintos. Os arquivos do A permanecem separados. Ausência do banco B exige executar antes o lote local descrito acima.

O carregador confere a coorte contra o gerador versionado e usa páginas de até 25 linhas (RAW: uma por página). O replay completo somente reconcilia. A preparação offline está na DATA-009; a carga e a reconciliação reais do B, especificamente autorizadas, estão na DATA-010. A prova real do A permanece vinculada à versão registrada na DATA-008. Isso não configura identidade de serviço, RLS ou isolamento entre páginas.

Para consultar o volume de uma publicação B concluída, com identidade autorizada:

```sql
SELECT reference_date, COUNT(*) AS registros,
       COUNT(DISTINCT customer_id) AS clientes_distintos
FROM workspace.bdp_customer_scale.silver_customer_geography
GROUP BY reference_date
ORDER BY reference_date;
```

O recorte reconciliado tem 300 registros e 300 clientes em cada uma das três datas; são os mesmos 300 IDs nas três referências. As contagens observadas vieram das linhas integralmente comparadas, não da execução dessa consulta de exemplo. A DATA-010 registra os resultados, a interrupção/retomada e os limites da evidência.

## Arquivos locais

`.local/` armazena contexto privado; `.venv/` contém o ambiente Python local. Ambos estão ignorados pelo Git. A documentação pública deve permitir continuidade sem acesso a esses diretórios. As condições de escopo, custo e autorização estão em [AGENTS.md](AGENTS.md#condições-operacionais).
