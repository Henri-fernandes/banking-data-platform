# Explorar os clientes e suas UFs

O lote B também foi publicado com nomes em português na [DATA-016](../specs/0020-layer-domain-execution.md). Para o novo layout, use o [guia por camada/domínio](layer-domain-migration.md) e o [kit em português](../sql/databricks/005_layer_domain_queries.sql). Este documento mantém os nomes anteriores dos lotes preservados.

Evidência de carga em 11/12/2026: [DATA-008, lote A](../specs/0012-databricks-geography-execution.md) e [DATA-010, lote B](../specs/0014-databricks-scale-execution.md). Este guia descreve esses conjuntos publicados; não faz uma nova consulta ao estado atual da conta.

| Namespace no catálogo workspace | Conteúdo comprovado |
|---|---|
| bdp_fixture | Fixture anterior: revisões cadastrais da DATA-002, em duas tabelas e uma view |
| bdp_customer_pilot | Lote A: três clientes, 27 UFs, um release; quatro tabelas Delta e uma view |
| bdp_customer_scale | Lote B: 300 clientes em três referências, 900 registros, 27 UFs, três releases; quatro tabelas Delta e uma view |

Para explorar o B, abra o [arquivo de consultas](../sql/databricks/003_customer_geography_queries.sql) no editor SQL com uma identidade autorizada e execute um SELECT por vez. Q2 usa o parâmetro customer_id do tipo String, por exemplo DEMO-001, conforme a [documentação de parâmetros nomeados](https://docs.databricks.com/aws/en/sql/user/queries/query-parameters). A execução de uma consulta no Databricks pode iniciar o warehouse; o kit desta entrega foi validado somente no SQLite local. Configuração e permissões continuam as existentes.

## Consultas e resultados

| Consulta | Uso | Resultado do recorte B |
|---|---|---|
| Q1 | Contar registros, clientes distintos e UFs por referência | Três linhas; 300 registros, 300 clientes e 27 UFs em cada data |
| Q2 | Consultar as referências de um cliente por parâmetro | DEMO-001 retorna três linhas, PF/SP; um ID ausente retorna zero |
| Q3 | Seguir origem e hashes dos artefatos publicados | Três releases, cada um ligado a um CSV cadastral e ao mesmo snapshot UF |
| Q4 | Conferir as linhas das tabelas/view | RAW 4; UFs 27; cadastros 900; releases 3; Silver 900 |

Os 300 IDs se repetem em 31/01, 28/02 e 31/03/2026, com os mesmos atributos sintéticos. Portanto, 900 registros não são 900 clientes diferentes. As datas são referências técnicas da amostra. O JSON IBGE foi capturado em 10/12/2026; seu uso não demonstra geografia histórica nas datas cadastrais.

## Objetos e relacionamentos

Todos os objetos abaixo pertencem a workspace.bdp_customer_scale. O [DDL](../sql/databricks/002_customer_geography.sql) é compartilhado com o A; o carregador renderiza o namespace conforme a coorte. As chaves e relações abaixo são lógicas, conferidas pelo pipeline; o DDL Delta não declara PK/FK.

```mermaid
erDiagram
    raw_artifact ||--o{ bronze_customer_reference : artifact_id
    raw_artifact ||--o{ bronze_state_reference : artifact_id
    raw_artifact ||--o{ dataset_release : customer_artifact_id
    raw_artifact ||--o{ dataset_release : state_artifact_id
    dataset_release ||--o{ silver_customer_geography : release_id
```

### raw_artifact — tabela Delta, quatro linhas

Grão: um artefato por fonte/referência/revisão. Chave lógica artifact_id. Guarda um JSON UF e três CSV cadastrais; os CSV têm os mesmos bytes, mas IDs diferentes por referência.

| Coluna | Tipo Delta | Significado |
|---|---|---|
| artifact_id | STRING | Identidade derivada da fonte, referência e conteúdo |
| source_name | STRING | Identificador da fonte pública ou sintética |
| reference_date | DATE | Referência lógica do artefato; para UF, data UTC da captura |
| revision | BIGINT | Revisão do artefato naquela fonte/referência |
| sha256 | STRING | SHA-256 dos bytes originais |
| byte_count | BIGINT | Quantidade de bytes originais |
| payload | BINARY | JSON/CSV original, preservado em bytes |
| captured_at | TIMESTAMP | Instante de captura registrado na ingestão |
| status | STRING | Estado do artefato; no B final, published |
| row_count | BIGINT | Registros interpretados do artefato |
| error_message | STRING, anulável | Erro de validação, quando houver; nulo no B publicado |
| source_url | STRING, anulável | URL da origem UF; nula para o CSV sintético |

### bronze_state_reference — tabela Delta, 27 linhas

Grão e chave lógica: (artifact_id, state_id). Uma UF por snapshot; state_code também é único dentro do artefato conferido.

| Coluna | Tipo Delta | Significado |
|---|---|---|
| artifact_id | STRING | Vínculo ao RAW UF |
| state_id | BIGINT | Identificador numérico da UF no snapshot |
| state_code | STRING | Sigla da UF, usada no relacionamento com clientes |
| state_name | STRING | Nome da UF |
| region_id | BIGINT | Identificador da região no snapshot |
| region_name | STRING | Nome da região |

### bronze_customer_reference — tabela Delta, 900 linhas

Grão e chave lógica: (artifact_id, customer_id). O mesmo customer_id aparece em três artefatos cadastrais distintos.

| Coluna | Tipo Delta | Significado |
|---|---|---|
| artifact_id | STRING | Vínculo ao RAW cadastral da referência |
| row_number | BIGINT | Posição do registro interpretado, começando em 1 |
| customer_id | STRING | Identificador sintético DEMO-001 a DEMO-300 |
| customer_type | STRING | Classificação de teste PF/PJ |
| state_code | STRING | Sigla da UF atribuída pelo gerador aprovado |

### dataset_release — tabela Delta, três linhas

Grão: uma publicação por referência/revisão. Chave lógica release_id. A publicação fixa os dois artefatos e o conjunto de contratos após a reconciliação.

| Coluna | Tipo Delta | Significado |
|---|---|---|
| release_id | STRING | Identidade da publicação e de suas entradas/contratos |
| reference_date | DATE | Referência cadastral publicada |
| revision | BIGINT | Revisão da publicação naquela referência |
| customer_artifact_id | STRING | RAW cadastral fixado pelo release |
| state_artifact_id | STRING | RAW UF fixado pelo release |
| contract_bundle_sha256 | STRING | Hash do manifesto de contratos de leitura/relacionamento |
| contract_manifest | STRING | Manifesto versionado dos contratos |
| published_at | TIMESTAMP | Instante de publicação registrado no snapshot |

### silver_customer_geography — view, 900 linhas

Grão e chave lógica: (release_id, customer_id). A view seleciona os clientes pelo customer_artifact_id do release e as UFs pelo state_artifact_id, relacionando state_code. O mesmo release_id se repete em seus 300 clientes.

| Colunas | Tipo Delta | Origem |
|---|---|---|
| release_id | STRING | dataset_release |
| reference_date | DATE | dataset_release |
| revision | BIGINT | dataset_release |
| customer_id, customer_type, state_code | STRING | bronze_customer_reference |
| state_id, region_id | BIGINT | bronze_state_reference |
| state_name, region_name | STRING | bronze_state_reference |
| customer_artifact_id, state_artifact_id | STRING | dataset_release |

As colunas das quatro tabelas são não anuláveis, exceto error_message/source_url em RAW. A validação confere o conteúdo completo antes de publicar; a presença de release é a barreira da view. Não há transação única entre tabelas nem isolamento contra outro escritor. Alterações diretas nas tabelas por outra identidade com permissão podem invalidar essa evidência.

## Regras e acesso

As regras vêm dos contratos versionados de [cadastro](../metadata/customer_reference.v1.json), [UF](../metadata/ibge_states.v1.json), [relacionamento](../metadata/customer_geography.v1.json) e [gerador B](../metadata/customer_geography_scale.v1.json). A coorte é de demonstração cadastral, sem identificadores pessoais reais ou evolução comercial simulada.

A prova real usou OAuth pessoal e permissões já existentes. Este kit não aplica grants, RLS ou identidade de serviço. O filtro customer_id seleciona linhas permitidas à identidade da conexão; fornecer um ID não concede acesso a elas. Integração com Friedman e segregação por visitante dependem de contrato e autorização próprios.

O encerramento do warehouse da DATA-010 foi confirmado após uma nova solicitação de parada. A primeira tentativa perdeu parte dos IDs de consulta; a retomada foi rastreada. O [registro da execução](../specs/0014-databricks-scale-execution.md) preserva esses limites. As consultas deste kit têm evidência local na [DATA-011](../specs/0015-customer-geography-query-kit.md), sem nova execução na conta.
