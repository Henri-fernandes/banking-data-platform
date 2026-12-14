# Catálogos por camada, schemas por domínio e nomes em português

Estado: diretriz lógica aceita pelo responsável em 11/12/2026, após discussão dos limites de hierarquia e dos nomes do piloto. Em 14/12, raw/bronze/silver e os cinco objetos B foram criados/publicados; carga e replay reconciliados na DATA-016. Gold e transição dos consumidores antigos continuam em escopo próprio. Autoria do desenho/mapeamento técnico: Codex, a partir da preferência confirmada pelo responsável; escopo e evidências na [DATA-012](../../specs/0016-layer-catalog-naming.md), com extensões datadas abaixo.

Usaremos catálogo para a camada e schema para o domínio, com nomes de negócio em português. A escolha permite o agrupamento solicitado, como gold.credito.ft_carteira_credito, mantendo três níveis. Os schemas bdp_customer_pilot/bdp_customer_scale continuam como evidência dos lotes existentes; não são o padrão alvo da base de negócio.

## Contexto e alternativas

Unity Catalog organiza objetos em catálogo.schema.objeto; não há schemas aninhados. O workspace do print do responsável é um catálogo chamado workspace, distinto do ambiente de trabalho. A documentação descreve a criação de outros catálogos, condicionada a privilégio CREATE CATALOG e armazenamento disponível. Isso não comprova a capacidade da nossa conta Free.

- **Escolhida:** catálogo por camada, schema por domínio. Facilita localizar camada e assunto no catálogo e permite planejar permissões nessas fronteiras.
- **Alternativa válida:** catálogo por domínio/ambiente, schema por camada, como credito.gold.ft_carteira. Favorece isolamento por equipe ou ciclo de vida, mas não foi o agrupamento visual escolhido para este projeto.
- **Alternativa de contingência, não selecionada:** manter workspace e combinar camada/domínio no schema, como workspace.gold_cred.ft_carteira_credito. Se a Free impedir novos catálogos, apresentar essa opção ao responsável; não substituir automaticamente o desenho aceito.

Catálogo/schema organizam objetos e governança; não representam, por si, compute dedicado ou isolamento de armazenamento. Criar nomes não aplica grants, RLS ou identidade de serviço. Permissões e armazenamento precisam de requisitos e verificação próprios, preservando custo adicional zero.

## Camadas e domínios

| Catálogo alvo | Responsabilidade | Schemas previstos no recorte cadastral |
|---|---|---|
| raw | Bytes originais e proveniência das fontes | ingestao |
| bronze | Registros interpretados na estrutura de origem | cadastro, referencia |
| silver | Relacionamento validado e publicações reconciliadas | cadastro, controle |
| gold | Produtos analíticos com grão e regras aprovados | cadastro, credito, risco_mercado são domínios de exemplo |

A separação RAW/Bronze é mantida porque o piloto preserva originais binários em RAW e registros estruturados em Bronze. Na terminologia medallion da Databricks, Bronze frequentemente abrange os dados raw; nossos dois papéis são explícitos. Nenhum catálogo/schema Gold precisa ser preenchido com tabelas vazias para demonstrar a arquitetura.

## Nomes dos objetos

Padrão: minúsculas, snake_case e sem acentos; nomes de negócio em português. Camadas mantêm raw/bronze/silver/gold. A camada sai do nome da tabela quando já está no catálogo. Nomes curtos devem conservar significado; não impor abreviações obscuras ou sufixos de lote/tamanho ao modelo principal.

O primeiro recorte de migração é o B, com os mesmos 300 clientes nas três referências. Os destinos abaixo foram publicados e reconciliados na DATA-016, após preparação/autorização próprias:

| Objeto atual em workspace.bdp_customer_scale | Objeto alvo | Natureza/grão preservados | Linhas |
|---|---|---|---:|
| raw_artifact | raw.ingestao.artefato | Tabela; um artefato de origem por identidade | 4 |
| bronze_customer_reference | bronze.cadastro.cliente | Tabela; artefato + cliente | 900 |
| bronze_state_reference | bronze.referencia.uf | Tabela; artefato + identificador UF | 27 |
| dataset_release | silver.controle.publicacao | Tabela; uma publicação por referência/revisão | 3 |
| silver_customer_geography | silver.cadastro.cliente_uf | View; publicação + cliente | 900 |

Referencia é um domínio compartilhado para geografia. Controle contém os metadados técnicos da publicação Silver. O lote A e bdp_fixture permanecem separados; não misturar seus três clientes com os 900 registros B nem copiá-los para o alvo por conveniência.

Reservar ft_ para fatos e dm_ para dimensões da Gold, conforme grão e função analítica. gold.credito.ft_carteira_credito e gold.cadastro.dm_cliente são exemplos de nomenclatura, sem modelagem ou criação aprovadas. dm_provisao não é uma decisão: classificação de tipos e valores provisionados podem exigir papéis/grãos distintos. Regras, medidas, histórico e chaves dimensionais dependem de requisitos de negócio.

## Mapeamento técnico de colunas do DDL

A preferência por português está aceita; os aliases abaixo concretizam o padrão usado pelo DDL. São correspondências um a um para os campos anteriores, sem redefinir tipos, nulabilidade, conteúdo ou grão. A DATA-012 registrou a proposta; a DATA-016 publicou os novos objetos com esses nomes, preservando os originais.

| Coluna atual | Nome alvo |
|---|---|
| artifact_id | id_artefato |
| source_name | cd_fonte |
| reference_date | dt_referencia |
| revision | nr_revisao |
| sha256 | hash_sha256 |
| byte_count | qt_bytes |
| payload | conteudo |
| captured_at | dh_captura |
| status | status |
| row_count | qt_registros |
| error_message | ds_erro |
| source_url | url_origem |
| state_id | cd_uf |
| state_code | sg_uf |
| state_name | nm_uf |
| region_id | cd_regiao |
| region_name | nm_regiao |
| row_number | nr_registro |
| customer_id | id_cliente |
| customer_type | tp_cliente |
| release_id | id_publicacao |
| customer_artifact_id | id_artefato_cliente |
| state_artifact_id | id_artefato_uf |
| contract_bundle_sha256 | hash_contratos |
| contract_manifest | manifesto_contratos |
| published_at | dh_publicacao |

cd_fonte continua sendo o identificador técnico da fonte, não seu nome de exibição. cd_uf/cd_regiao preservam os códigos da origem. nr_registro mantém a posição do registro interpretado, começando em 1, excluindo o cabeçalho CSV. id_cliente preserva os IDs DEMO; não introduz chave dimensional. As datas cadastrais e de captura geográfica permanecem distintas.

Os bytes RAW, cabeçalhos CSV/JSON originais, valores de source_name/status, IDs/hashes e manifesto dos contratos existentes são preservados. Traduzir nomes físicos não autoriza reescrever os originais ou traduzir o conteúdo de contratos v1. A representação física alvo precisa de versão/mapeamento explícitos nos carregadores e leitores.

## Plano de migração e transição

1. **Inspeção de capacidade:** com autorização específica para OAuth, consultar identidade, catálogos/metastore acessíveis, privilégios relevantes e informações disponíveis de armazenamento padrão. Não criar objetos, conceder permissões ou iniciar SQL nessa inspeção. Registrar limitações de visibilidade; ausência de metadado não prova ausência de privilégio. Não publicar dados pessoais de grants/identidade.
2. **Preparação local:** após a inspeção, delimitar o DDL e o carregador para os cinco destinos B, com mapeamento/versionamento de colunas, marcador de propriedade, recusa de colisões e plano determinístico. Validar por testes e simulação antes de pedir criação/migração remota. Não incorporar Gold financeiro ao recorte.
3. **Criação/carga autorizadas:** obter autorização explícita dos catálogos, schemas, tabelas/view e dados concretos. Usar armazenamento/warehouse existentes admitidos pela Free; se exigir storage externo, credencial nova, upgrade ou grant não autorizado, parar e registrar. Não contornar limites com mudança silenciosa de arquitetura.
4. **Reconciliação:** conferir os quatro RAW byte a byte, hashes/IDs/metadados, 27 UFs, 900 cadastros, três publicações e 900 linhas da view, 300 clientes distintos/por referência. Comparar campos pelo mapeamento, preservando semântica temporal e contratos. Não alegar transação entre catálogos/tabelas ou múltiplos escritores.
5. **Transição de escrita/leitura:** atualizar carregadores, planos, contratos de projeção, consultas e documentação; validar publicação/replay e tratamento de falhas. Os planos antigos mantêm suas evidências históricas e hashes; novos nomes exigem reconstrução/revisão do plano. Não renomear apenas no catálogo enquanto os escritores esperam os nomes antigos.
6. **Desativação posterior:** conservar os objetos atuais durante a comparação. Compatibilidade e desativação devem ser propostas conforme os consumidores reais; não executar DROP/REPLACE ou remover evidências automaticamente. Autorizações anteriores dos lotes não cobrem essa migração.

## Referências verificadas na discussão de 11/12/2026

- [Hierarquia e papel dos schemas](https://docs.databricks.com/aws/en/schemas/): três níveis e organização lógica.
- [Criação de catálogos](https://docs.databricks.com/aws/en/catalogs/create-catalog): requisitos de privilégio/armazenamento.
- [Armazenamento padrão](https://docs.databricks.com/aws/en/storage/default-storage): opção documentada para workspaces serverless, sujeita a privilégio e disponibilidade; não é prova da nossa conta Free.
- [Medallion](https://docs.databricks.com/aws/en/lakehouse/medallion): responsabilidades de Bronze/Silver/Gold e caráter recomendado do padrão.

A documentação pública não substitui a inspeção e a execução autorizadas na conta. Na DATA-012 não houve OAuth nem criação/alteração remota.

## Inspeção posterior: 11/12/2026

A [DATA-013](../../specs/0017-catalog-capability-inspection.md) consultou a conta por OAuth autorizado, somente leitura. Foram observados workspace, samples e system; os quatro nomes alvo não apareceram na listagem visível. O catálogo workspace informa armazenamento, mas o metastore não informou campos de raiz. As atribuições retornadas não permitiram estabelecer CREATE_CATALOG para a identidade ativa; consultas por grupos tiveram erros de resolução. Não concluir falta de permissão, falta de armazenamento ou bloqueio da Free a partir desses limites.

O desenho lógico permanece aceito. A DATA-013 prepara um teste mínimo de criação apenas de raw, ainda sujeito a autorização específica; nenhum catálogo/schema/tabela foi criado ou migrado na inspeção.

## Teste REST posterior: 14/12/2026

Após autorização específica, a extensão da DATA-013 tentou criar somente raw, sem storage_root explícito: ausência anterior confirmada, uma invocação POST recusada e ausência posterior confirmada. O diagnóstico sanitizado identificou termos de armazenamento, sem preservar a mensagem integral; não estabelece causa exclusiva ou proibição geral da Free. Nenhum SQL/warehouse, grant, tabela ou outro catálogo foi alterado.

A documentação distingue a API que herda storage do metastore da criação SQL/interface com armazenamento padrão em workspaces serverless. Ao encerrar o teste REST, esta segunda via ainda não havia sido testada na conta. A DATA-013 concretizou uma tentativa SQL limitada e o mapeamento alternativo workspace com schemas camada/domínio. A alternativa continua não selecionada; não iniciar migração ou mudar o padrão apenas por causa da recusa REST.

## Teste SQL e preparação local: 14/12/2026

Com autorização específica posterior, CREATE CATALOG raw retornou SUCCEEDED; GET confirmou raw com owner/comentário esperados, MANAGED_CATALOG, isolation_mode OPEN e campos de storage não vazios. O warehouse existente começou STOPPED e terminou STOPPED após nova solicitação de parada/acompanhamento. Isso comprova esse catálogo pela via SQL; não comprova os demais destinos ou governança de acesso. Nenhuma tabela foi criada/copiada e nenhuma localização externa ou grant foi configurado.

A [DATA-014](../../specs/0018-layer-domain-ddl-preparation.md) prepara o DDL de quatro tabelas/view com o mapeamento aceito. A representação física usa bdp.customer_geography.layout=layer_domain_pt_v1; o marcador semântico version=1 é conservado. Tipos/nulabilidade e SELECT traduzido foram verificados localmente. A criação remota dos objetos, o plano determinístico e a adaptação dos escritores/leitores ainda faltam. A aprovação de nomenclatura não autoriza executar esse DDL.

## Publicação do layout B: 14/12/2026

A [DATA-016](../../specs/0020-layer-domain-execution.md) executou, com autorização específica posterior, o plano/carregador da DATA-015. Os cinco destinos do mapeamento foram criados e seus dados reconciliados integralmente: quatro RAW, 27 UFs, 900 cadastros/view e três publicações. O replay somente leu; o warehouse terminou STOPPED. Os nomes de tabelas/colunas em português estão agora disponíveis nesse recorte, preservando os originais e contratos v1. A alternativa workspace não foi selecionada.

Objetos e consumidores antigos permanecem disponíveis sob seus nomes, sem renomeação, DROP, grants ou redirecionamento automático. A adoção por consumidores, novos produtos Gold e regras financeiras precisam de demandas próprias; os exemplos de fatos/dimensões continuam exemplos. As seções de preparação acima registram seus estados históricos, não a indisponibilidade atual dos destinos B publicados.
