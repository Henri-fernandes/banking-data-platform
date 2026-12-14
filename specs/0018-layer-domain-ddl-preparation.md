# DATA-014: DDL local por camada/domínio em português

Data: 14/12/2026. Base: 70580f70b66066eba56166609756037a2ffafc65 e extensão SQL da DATA-013 no mesmo trabalho local. A criação de raw foi comprovada; tabelas, schemas de negócio e demais catálogos ainda não foram criados por essa extensão.

## Escopo e autorização

Concretizar o mapeamento aprovado na [decisão 0001](../docs/decisions/0001-layer-catalog-naming.md) em um primeiro DDL revisável para o lote B: quatro tabelas Delta e uma view com nomes/colunas em português. Preparação local abrangida pela autonomia das primeiras versões e pela fase de preparação do desenho aprovado; não requer uso de OAuth ou criação remota adicional.

Arquivo: sql/databricks/004_customer_geography_layer_domain.sql. DDL explícito, sem IF NOT EXISTS, DROP, REPLACE, grants, LOCATION, criação de catálogos/schemas ou dados. Requer raw.ingestao, bronze.referencia, bronze.cadastro, silver.controle e silver.cadastro previamente preparados por execução especificamente autorizada. Gold não entra nesse recorte. Os leitores/escritores existentes continuam nos nomes antigos; não apontá-los para o layout novo.

Preservar ordem/tipos/nulabilidade, grão, bytes RAW, IDs/hashes e conteúdo dos contratos v1. Conservar o marcador semântico bdp.customer_geography.version=1 nas tabelas e distinguir a representação física pelo marcador novo bdp.customer_geography.layout=layer_domain_pt_v1. O futuro executor deverá verificar ambos, propriedade e ausência de colisões antes de aceitar objetos; o DDL isolado não implementa essas verificações. Chaves/relacionamentos permanecem lógicos, sem constraints de chave ou transação entre catálogos.

## Verificação prevista e limites

Comparar as quatro assinaturas físicas com o DDL 002 após aplicar os 26 aliases aprovados, incluindo campos opcionais. Conferir a projeção da view e executar seu SELECT em SQLite B aberto somente leitura, substituindo somente as três referências físicas por subconsultas que projetam os aliases. Comparar todas as 900 linhas e contagens por referência aos dados originais. Não criar objetos no SQLite B nem executar DDL/SQL no Databricks para verificar este arquivo.

Conferir links/UTF-8/LF/escopo, git diff --check e hashes do ambiente/dados preservados. Essa prova local verifica mapeamento/junções sobre o snapshot, sem validar parser Spark, criação Delta ou migração. Sem mudança do bootstrap/verificador/testes, não repetir a suíte local apenas por documentação/DDL sem consumidor; CI existente continua obrigatório para integração. Registrar hashes, comandos/resultados e limites abaixo. Autoavaliação do executor, sem revisão independente.

Próximo passo permitido: preparar este DDL e verificá-lo localmente. Ainda faltam plano determinístico, contrato físico executável, preflight de propriedade/colisões, carregador com nomes alvo, testes de publicação/replay/falha e reconciliação. Somente após isso apresentar criação de bronze/silver, schemas, quatro tabelas/view e migração B para autorização específica; não usar a autorização de raw para executar essas etapas.

## Evidências locais

Em 14/12/2026, `.\.venv\Scripts\python.exe -B artifacts/verify_layer_domain_ddl.py` retornou 0. As quatro tabelas contêm 31 campos com ordem/tipos/nulabilidade correspondentes ao DDL 002 após aplicar os 26 aliases da decisão; a view projeta 12 campos, total de 43. O SELECT novo, com as três referências físicas substituídas por subconsultas de aliases, retornou exatamente as 900 linhas anteriores no SQLite B em mode=ro/query_only=ON: 300 clientes distintos e 300 linhas em cada uma de 31/01, 28/02 e 31/03/2026. O banco permaneceu idêntico por SHA-256, 0f66f7b5058bda6823d082e0ffcf6f96d0f5a0f9c1c1b707c2e40addccf8e7a7.

SHA-256 do DDL preparado: f5bb7bfa9b061d3be31d2cb362b340d43457c8ae4928c490ef611d71262d8d6a. Fonte DDL 002: 8bd62af8ce0d28c77b6a56067da10efb0bd6ab6c11993cb62136cc70fa8d3c15. Relatório ignorado em artifacts/layer_domain_ddl_preparation_evidence.json. O primeiro extrator pontual de aliases falhou por não aceitar dígitos em nomes como sha256; corrigir a regex no verificador operacional produziu os 26 aliases, sem mudar o mapeamento nem os dados.

Alcance: assinaturas estáticas e comportamento da projeção/junções no snapshot SQLite. Não houve parser Spark, CREATE TABLE/VIEW Delta, teste de publicação/replay ou adaptação de carregadores. Não apresentar este DDL isolado como migração pronta. A criação real de raw e o encerramento do warehouse pertencem à DATA-013; nenhuma nova chamada Databricks foi feita para verificar a DATA-014. Autoavaliação do executor, sem revisão independente.

Conferência conjunta com a extensão SQL da DATA-013: sete arquivos UTF-8/LF, 31 Markdown e 163 links locais, escopo e git diff --check aprovados, retorno 0. Os 45 artefatos protegidos da execução SQL e os 861 arquivos da .venv permaneceram idênticos por SHA-256. Nenhum carregador, teste, contrato, fixture, DDL anterior ou workflow foi alterado. Evidência local com hashes em artifacts/raw_catalog_sql_and_ddl_doc_verification.json. Integração somente com CI do head final; registrar também CI da main no PR, sem tratá-lo como prova Delta. Estado: DDL preparado e verificado no alcance local descrito; execução e migração remotas pendentes.

Publicação: [PR #18](https://github.com/Henri-fernandes/banking-data-platform/pull/18), branch docs/raw-catalog-sql-test, DDL no commit 9beb7489136f750cf61c4577ec8750ed8902fafe, SHA-256 preservado acima. Esta atualização documental não altera o DDL verificado. O PR registrará os runs/SHAs efetivamente verificados; integrar somente após CI do head final. Próximo passo permitido: implementar localmente o plano/preflight/carregador e seus testes, sem OAuth ou criação de novos objetos remotos; apresentar o plano concreto antes de pedir autorização de execução.

Continuidade: PR #18 integrado em c5b85abd58dbf23077d96ee77fdc8495428baf50, CI push 49318170302: 97 testes, zero skips. O responsável respondeu "avance" à preparação local do plano/carregador com testes; implementação e limites estão na [DATA-015](0019-layer-domain-loader-preparation.md). DDL e contratos anteriores preservados; nenhuma nova autorização de conta está implícita.
