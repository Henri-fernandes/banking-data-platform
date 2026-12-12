# DATA-011: consultas e dicionário do cadastro relacionado

Data: 11/12/2026. Base: 3c87960c94f5bf4d3b16a4695944d66ca9ec40fc, DATA-010 integrada no [PR #13](https://github.com/Henri-fernandes/banking-data-platform/pull/13); CI push 48904891545 aprovou 97 testes, zero skips.

## Objetivo e escopo

O responsável pediu "avance" e perguntou se já há algo no Databricks. O lote B foi carregado/reconciliado na DATA-010: quatro tabelas Delta e uma view, 300 clientes em três referências (900 registros). A próxima entrega delimitada torna esse conjunto explorável por consultas versionadas e um dicionário, usando a autonomia de pequenas versões já vigente.

Entregar um arquivo de quatro SELECTs e um guia de objetos, grão, colunas, relações, referências, resultados esperados e escopo de acesso. Validar as consultas contra o SQLite B somente leitura, com substituição explícita apenas do prefixo de namespace. Sem OAuth, SQL na conta, objetos remotos, dependências, novas fontes ou regras financeiras nesta entrega. A autorização remota da DATA-010 mantém seu recorte histórico; o kit não configura Gold, Serving ou integração Friedman.

## Plano e aceite

1. sql/databricks/003_customer_geography_queries.sql contém quatro consultas identificadas: volumes por referência; histórico de um customer_id parametrizado; proveniência dos dois artefatos de cada release; contagens das quatro tabelas/view. Usar somente SELECT, identificadores fixos e :customer_id como valor; não concatenar parâmetros.
2. docs/customer-geography.md descreve os namespaces existentes com evidência datada, quatro tabelas/view B, cada coluna e relação. Separar referência cadastral do snapshot geográfico e explicar 300 IDs versus 900 registros. Acesso foi comprovado com identidade pessoal; filtros não concedem permissão nem demonstram segregação. Nenhum contrato de consumo entre sistemas é estabelecido.
3. Executar as quatro consultas no SQLite B em mode=ro, removendo apenas workspace.bdp_customer_scale.; conferir três datas com 300 registros/clientes e 27 UFs, histórico DEMO-001 com três linhas, literal com sintaxe SQL retornando zero linhas, proveniência com hashes/releases exatos e contagens 4/27/900/3/900. Comparar hash do banco e arquivos anteriores antes/depois.
4. Revisar conteúdo/links/UTF-8/LF e git diff --check. Sem testes novos que reproduzam o SQL: a execução real local das consultas é a verificação desta entrega estática. CI existente continua obrigatório antes de integrar, com resultado do head/main registrado no PR. Não atribuir a esta versão execução Spark ou nova consulta ao Databricks.

Aceite: AC-01 consultas somente leitura e parâmetro tratado como dado; AC-02 resultados locais correspondentes ao B; AC-03 dicionário preciso e referências temporais/acesso claros; AC-04 arquivos e ambiente preservados; AC-05 evidências/limites/handoff publicados. Revisão pelo executor, sem revisão independente.

Arquivos: SQL e guia novos, AGENTS, README, continuidade DATA-010 e esta especificação. Scripts, DDL, contratos, fixtures e CI permanecem inalterados.

## Evidências e limites

Em 11/12/2026, na branch feat/customer-geography-query-kit, as quatro consultas foram executadas pelo Python do projeto em SQLite real, com URI mode=ro e PRAGMA query_only=ON. O comando foi `.\.venv\Scripts\python.exe -B -`, por driver transitório que removeu somente workspace.bdp_customer_scale. dos identificadores. Parâmetros foram passados separadamente ao execute, sem interpolação.

| Consulta/ensaio | Resultado |
|---|---|
| Q1 | Três datas em ordem; 300 registros, 300 clientes distintos e 27 UFs em cada uma |
| Q2 com DEMO-001 | Três linhas nas referências aprovadas, PF/SP |
| Q2 com DEMO-999 e com literal semelhante a SQL | Zero linhas em ambos; o literal foi tratado como dado |
| Q3 | Três releases iguais aos do plano B; cada CSV com 300 linhas e hash d0558389864d829691ff55cdaf2640a2580ae9f04a156644bf4337763cdfb2e8; UF com hash 7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596 e referência 2026-12-10 |
| Q4 | RAW 4, UF 27, cadastros 900, releases 3, Silver 900 |
| Preservação | SHA-256 dos 30 arquivos artifacts/ existentes idêntico antes/depois; os 861 arquivos .venv também permaneceram idênticos |
| Revisão de arquivos | 26 Markdown, 146 links locais existentes; seis arquivos da entrega UTF-8/LF, escopo/literais privados conhecidos e git diff --check aprovados; scripts/DDL/testes/contratos/fixtures/CI sem diff |

Evidência local ignorada em artifacts/customer_geography_query_kit_evidence.json: resultados, hashes dos arquivos preservados e SHA-256 do banco B 0f66f7b5058bda6823d082e0ffcf6f96d0f5a0f9c1c1b707c2e40addccf8e7a7. SQL verificado: b3faef17b1eba0c7174ac311677320d1ab84c815beec063ea359be7bbdd935a8. Guia verificado: 867748528b98e433ef2b399f4fb26271c201c011a164ccccf472b0222bcf638b.

A [documentação oficial de parâmetros nomeados](https://docs.databricks.com/aws/en/sql/user/queries/query-parameters), consultada em 11/12/2026, confirma uso de :nome e parâmetros String no editor SQL. Isso é evidência documental de sintaxe/superfície; as quatro consultas deste kit não foram executadas no Spark/Databricks nesta entrega. Não houve OAuth, chamada à conta ou reinício de warehouse. A existência/carregamento dos objetos é a prova datada da DATA-010, não uma nova inspeção remota.

AC-01 a AC-05 atendidos no alcance local/documental. Sem novos testes que espelhem o SQL ou repetição da suíte local por arquivos estáticos; a execução real SQLite acima é a verificação específica. CI existente é exigido antes da integração e não prova execução do kit no Databricks. Revisão pelo executor, sem revisão independente.

Publicação: [PR #14](https://github.com/Henri-fernandes/banking-data-platform/pull/14), branch feat/customer-geography-query-kit, implementação 056a8ba2698ecf7f1f0fb5f020e57d4bf68488ae. Esta atualização documental preserva os hashes verificados. O PR reúne CI do head final e da main integrada, quando disponíveis; a execução específica das consultas continua evidência local separada da suíte de CI.

Estado: kit implementado/verificado localmente e publicado no PR #14. Handoff: integrar somente com CI aprovado no head atual e registrar resultado no PR, preservando branch/histórico. Exploração manual pode usar os SELECTs com identidade autorizada; esta entrega não estabelece interface Friedman, regras financeiras ou escopo multiusuário.

Continuidade: PR #14 integrado em a6457b68097839213eea190b0ac1571988005ae6; [CI push 48907034277](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48907034277) aprovou 97 testes, zero skips. O responsável aprovou depois catálogos por camada, schemas por domínio e nomes em português; a [DATA-012](0016-layer-catalog-naming.md) registra essa decisão e prepara o mapeamento/plano. O kit atual permanece válido para os objetos existentes; nenhum nome foi trocado por essa decisão documental.
