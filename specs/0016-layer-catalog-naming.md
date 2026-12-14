# DATA-012: organização por camada/domínio e nomes em português

Data: 11/12/2026. Base: a6457b68097839213eea190b0ac1571988005ae6, DATA-011 integrada no [PR #14](https://github.com/Henri-fernandes/banking-data-platform/pull/14); CI push 48907034277 aprovou 97 testes, zero skips.

## Requisito recebido e autorização

Após consultar os dados no Databricks, o responsável pediu nomes menores, principalmente em português, e organização por camadas/domínios. Foi apresentada a hierarquia catálogo.schema.objeto, com catálogos raw/bronze/silver/gold e schemas por domínio, incluindo cadastro, credito e risco_mercado. O responsável confirmou: "sim fica bem melhor e os nomes melhores". A escolha lógica está aprovada; a criação de catálogos na conta Free e a migração física não foram executadas nem autorizadas por essa aprovação de desenho.

Registrar a decisão e um mapeamento revisável antes de implementar a migração. Manter as cargas existentes e suas evidências. O fluxo Git autônomo cobre esta entrega documental. Nenhum OAuth, inspeção de conta, DDL/DML remoto, instalação, custo adicional ou regra financeira nova.

## Entrega e verificações

1. docs/decisions/0001-layer-catalog-naming.md registra contexto, alternativas, escolha, responsabilidades das camadas, mapeamento dos cinco objetos B e dos nomes de colunas, restrições/pendências e fases de migração. Separar nomes escolhidos dos exemplos futuros de Gold.
2. GLOSSARY.md registra termos do cadastro/publicação já usados, sem impor detalhes físicos ou significado financeiro ainda indefinido. Arquitetura aponta para a decisão; README distingue padrão alvo dos objetos realmente carregados.
3. Conferir o mapeamento contra o DDL e o plano B existentes, garantindo cinco objetos, cobertura de todas as colunas, nomes válidos/únicos e tipos/grãos/identidades preservados. Não modificar DDL, contratos, carregadores, consultas existentes ou bancos para obter esse resultado.
4. Revisar conteúdo, links, UTF-8/LF, escopo e git diff --check, usando o Python do projeto quando necessário. Conferir hashes de artifacts/ e .venv. Sem repetir a suíte local por prosa; integrar somente com CI do head atual e registrar CI da main no PR.

Aceite: AC-01 escolha com autoria e estado claros; AC-02 mapeamento coerente/português sem hierarquia inválida; AC-03 migração com preservação e critérios de reconciliação; AC-04 capacidade Free/credenciais/DDL claramente pendentes; AC-05 evidências e continuidade verificadas. Autoavaliação do executor, sem revisão independente.

Arquivos: decisão e glossário novos; AGENTS, README, docs/architecture.md, continuidade DATA-011 e esta especificação. Implementação e dados anteriores preservados.

Próximo passo proposto: inspeção somente leitura da identidade, privilégios relevantes, catálogos/metastore e armazenamento padrão da conta, sem iniciar SQL ou criar objetos. Isso depende de autorização específica para o OAuth. Metadados favoráveis não equivalem a uma criação de catálogo bem-sucedida; DDL e execução devem vir em etapas posteriores, concretas e delimitadas.

## Evidências e limites

Em 11/12/2026, na branch docs/layer-catalog-naming, `.\.venv\Scripts\python.exe -B -` verificou o mapeamento contra o SQLite B aberto em mode=ro e query_only=ON. Os cinco objetos coincidem com as quatro tabelas/view existentes. Foram identificados 26 nomes distintos de coluna, todos cobertos por aliases válidos/únicos, totalizando 43 campos entre os cinco objetos. SELECTs com os aliases propostos retornaram os mesmos valores/bytes dos campos originais, sem alteração de dados. Retorno 0.

Essa verificação prova cobertura, ausência de colisão e preservação dos valores nas projeções locais. Não executa nem valida DDL Delta, criação de catálogos, permissões ou migração na conta. O ADR preserva tipos/nulabilidade/grãos como requisito para o DDL futuro; o alias SQLite não comprova a implementação física futura.

Verificação documental: 29 Markdown e 152 links locais existentes; sete documentos da entrega em UTF-8/LF, escopo e ausência dos literais privados conhecidos conferidos; git diff --check aprovado. Os 32 arquivos artifacts/ anteriores e os 861 arquivos da .venv permaneceram idênticos por SHA-256. Scripts, SQL, testes, contratos, fixtures e CI sem diff. Sem OAuth, rede de conta, instalação, DDL/DML remoto ou mudança de permissões/compute.

Evidência local ignorada em artifacts/layer_catalog_naming_evidence.json: mapeamento, cobertura e hashes dos arquivos preservados. SHA-256 da decisão/mapeamento verificados: f86c9002c016d1a008febddb1097683beca001f1a2f482a7448287e49f41fd16. A suíte local não foi repetida por prosa; CI do head atual continua obrigatório. Autoavaliação, sem revisão independente.

AC-01 a AC-05 atendidos no alcance documental/local. A inspeção da Free e o DDL/execução remotos permanecem pendentes de autorização e evidência próprias. Os objetos atuais continuam com seus nomes e dados; esta entrega não publica os nomes alvo como se já existissem.

Publicação: [PR #15](https://github.com/Henri-fernandes/banking-data-platform/pull/15), branch docs/layer-catalog-naming, decisão/mapeamento no commit 53d169d94ba72d2235dff58d6ac70a17dceffc75. Esta atualização documental preserva o hash verificado. O PR reúne o CI do head final e da main integrada, quando disponíveis; CI não inspeciona nem cria objetos na conta Databricks.

Estado: decisão lógica aprovada e mapeamento verificado/publicado no PR #15. Handoff: integrar somente com CI aprovado no head atual e registrar resultado no PR, preservando branch/histórico. Em seguida submeter o pedido específico de inspeção somente leitura descrito acima. Nenhuma afirmação de novos catálogos disponíveis ou migração concluída.

Continuidade: PR #15 integrado em bbf81915e2cb224b0342fe72465d0bd0828ffade; CI push 48912447928 aprovou 97 testes, zero skips. O responsável respondeu "avance" ao pedido específico de OAuth para inspeção somente leitura; execução e limites estão na [DATA-013](0017-catalog-capability-inspection.md). Essa autorização não abrange criação ou migração.
