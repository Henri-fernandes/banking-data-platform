# DATA-004: proposta de expansão da base cadastral

Data: 10/12/2026. Base: eeeff7365ab098631a9fdc63b3c24c566f415e6b, DATA-003 integrada no PR #6; CI push 48623975017 aprovou 54 testes, zero skips.

## Objetivo, autoria e estado

Construir uma primeira base relacionada: clientes fictícios associados a uma referência pública de UFs. O responsável pediu avançar na proposta de fontes, período, volume, tabelas, relacionamentos, regras e permissões antes de implementar novas camadas. Esta entrega é documental e de pesquisa pública, coberta pelo avanço autônomo e fluxo Git das primeiras versões. Não cria tabelas, geradores, contratos novos, infraestrutura ou permissões; não usa OAuth.

Autoria da proposta técnica: Codex. Autoridade para definir o produto e aprovar o recorte: responsável pelo projeto. Os volumes, datas e prioridade cadastral abaixo são recomendações de teste, não requisitos de negócio já recebidos. Recomenda-se clientes + UFs para aproveitar os dados existentes e exercitar relacionamentos sem introduzir cálculos financeiros.

Resultado esperado: responder quais clientes fictícios pertencem a cada UF, manter revisões rastreáveis e provar relacionamento, recusa de órfãos e repetição sem duplicação. Contas, movimentações e crédito continuam no roteiro posterior, dependentes de requisitos próprios; não serão simulados por inferência nesta proposta.

## Fontes e referências verificadas

| Fonte | Papel proposto e evidência | Limite |
|---|---|---|
| CSV sintético atual, DATA-001 | Três clientes DEMO, PF/PJ e UF, com duas versões válidas e uma rejeitada; reutilizar os arquivos existentes | Nenhum nome, CPF/CNPJ, saldo, taxa ou identificador real |
| IBGE, API de Localidades/UFs | Referência pública para código, sigla, nome e região; [catálogo governamental](https://www.gov.br/conecta/catalogo/apis/registro-referencia-ufs) identifica IBGE como gestor e aponta a documentação da API | Snapshot observado na captura; não é histórico territorial válido em qualquer data passada |
| Gerador cadastral futuro | Amostra determinística proposta de 300 DEMO-001 a DEMO-300, nos mesmos três campos do CSV | Distribuição apenas para exercitar o pipeline; não representa perfil populacional ou comercial |
| BCB/SGS, somente candidato posterior | O [catálogo da série 11](https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic) identifica a série, unidade % ao dia e licença ODbL; informa limite de dez anos para consultas diárias JSON/CSV por período | Não escolhida para ingestão; não equivale a taxa de empréstimo e não será aplicada a clientes fictícios |

Consulta de pesquisa, sem autenticação e sem ingestão: GET [UFs ordenadas por ID](https://servicodados.ibge.gov.br/api/v1/localidades/estados?orderBy=id). O Python do projeto, usando urllib da biblioteca padrão, recebeu HTTP 200, 2.446 bytes de JSON, 27 registros, 27 IDs/siglas únicos e cinco IDs de região. Campos observados: id, sigla, nome e regiao. Os códigos MG=31, RJ=33 e SP=35 cobrem as UFs dos fixtures existentes. SHA-256 da resposta observada: 7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596. O corpo não foi salvo nem enviado ao Git; um download futuro terá nova captura/hash próprios.

A ferramenta web não conseguiu abrir a [documentação IBGE](https://servicodados.ibge.gov.br/api/docs/localidades) nem o endpoint; isso foi registrado como limitação dessa ferramenta. A chamada HTTP direta acima funcionou. Não inferir que a rede de saída do Databricks permite a mesma consulta; a proposta inicial captura no ambiente local e leva somente o lote aprovado ao destino quando autorizado.

Licença específica da API IBGE não foi identificada nas páginas oficiais acessíveis consultadas. O contrato futuro registrará o estado dessa informação e a atribuição ao IBGE; não copiará a licença ODbL do BCB nem a licença do rodapé de um portal para o conjunto. Esta entrega publica somente modelo, links e evidência de pesquisa, sem redistribuir o snapshot externo.

## Período e volume propostos

| Lote | Referências | Volume e propósito |
|---|---|---|
| A: primeiro relacionamento | Clientes: 31/01/2026, revisão válida v2; UFs: snapshot capturado na futura execução | Três clientes na saída relacionada e 27 UFs esperadas conforme a pesquisa; manter originais v1/v2/rejeitado para regressão |
| B: ampliação controlada | 31/01, 28/02 e 31/03/2026; datas da simulação, sem carteira financeira | 300 clientes por referência; 900 registros cadastrais válidos históricos; três publicações, uma por referência, vinculadas ao mesmo snapshot de UFs |
| Ensaios de falha | Separados dos dados válidos, nas mesmas referências técnicas | Chave repetida recusa o arquivo cadastral; UF ZZ recusa a publicação relacionada, embora o CSV possa ser sintaticamente válido. Nenhum caso substitui uma publicação válida |

O catálogo de UFs capturado agora ou no futuro não será apresentado como fotografia oficial de janeiro a março. O vínculo serve para enriquecer a simulação com uma referência identificada por artefato. As datas de referência do cliente e o instante de captura da UF ficam separados.

Para B, IDs podem permanecer DEMO-NNN, pois 300 cabe no formato atual. Proposta de geração: preservar os três cadastros v2 como sementes e gerar DEMO-004 a DEMO-300, alternando PF/PJ e distribuindo UFs em círculo por código, com configurações e algoritmo versionados. Os cadastros podem permanecer iguais nas três referências; isso testa partições/referências, sem simular comportamento comercial. Essas escolhas são hipóteses técnicas visíveis, sem pretensão de realismo. Não aumentar volume automaticamente por haver capacidade disponível.

## Tabelas, grãos e relações

O fixture atual permanece separado e reproduzível. A usará um banco próprio, proposta artifacts/customer_geography_pilot.sqlite3. B usará outro arquivo, artifacts/customer_geography_scale_pilot.sqlite3, para conservar A e medir suas 900 linhas sem misturar o lote inicial de três clientes ou apagar histórico. O mapeamento remoto futuro de A é um schema dedicado bdp_customer_pilot no catálogo autorizado; o nome é uma proposta, não um recurso criado/autorizado por este documento.

| Objeto proposto | Grão, chave e campos principais | Relações |
|---|---|---|
| raw_artifact | Um artefato por fonte/referência/hash; artifact_id, source_name, reference_date, revision, sha256, byte_count, payload, captured_at, status, row_count, error_message | Preserva JSON público e CSV sintético originais; referência do CSV é a data simulada, e referência da UF é a data UTC da captura, sem inventar vigência histórica |
| bronze_state_reference | Uma UF por artifact_id; PK (artifact_id, state_id), unicidade (artifact_id, state_code); state_id inteiro, state_code/nome string, region_id inteiro e region_name string | artifact_id -> RAW; campos extraídos do mesmo snapshot IBGE |
| bronze_customer_reference | Um cliente por artifact_id; PK (artifact_id, customer_id), linha única; customer_id, customer_type e state_code string | artifact_id -> RAW; mantém o contrato cadastral v1 para interpretação do CSV |
| dataset_release | Uma publicação aprovada por referência/revisão do único cadastro do piloto; PK release_id, único (reference_date, revision); customer_artifact_id, state_artifact_id, versões/hash do conjunto de contratos e published_at | FKs para os dois artefatos; só recebe publicação após conferir fonte/status, contratos, contagens, unicidade e correspondências |
| silver_customer_geography, view | Um cliente por release_id; chave lógica (release_id, customer_id); preserva referência/revisão, campos cadastrais, UF/região e os dois artifact_id | Junta Bronze pelos artefatos fixados na publicação e por state_code; não escolhe implicitamente o snapshot de UF mais recente |

```mermaid
erDiagram
    RAW_ARTIFACT ||--o{ BRONZE_STATE_REFERENCE : estrutura
    RAW_ARTIFACT ||--o{ BRONZE_CUSTOMER_REFERENCE : estrutura
    RAW_ARTIFACT ||--o{ DATASET_RELEASE : fixa_dois_artefatos
    DATASET_RELEASE ||--o{ SILVER_CUSTOMER_GEOGRAPHY : publica
    BRONZE_CUSTOMER_REFERENCE ||--o{ SILVER_CUSTOMER_GEOGRAPHY : cliente_por_publicacao
    BRONZE_STATE_REFERENCE ||--o{ SILVER_CUSTOMER_GEOGRAPHY : UF_por_publicacao
```

O diagrama representa a cardinalidade lógica proposta. Para uma publicação, cada cliente deve encontrar exatamente uma UF; uma UF pode ter zero ou vários clientes. A validação usa os dois artifact_id e a sigla, sem junção por nome. Region_id/region_name permanecem atributos da referência; não há necessidade demonstrada de uma tabela de regiões separada neste piloto.

No lote B inicial, a view histórica poderá ter 900 linhas, mas há somente 300 clientes distintos e 300 em cada referência. Uma correção posterior acrescenta histórico, cria nova revisão/publicação e preserva a anterior; consultas que querem apenas a revisão atual devem selecioná-la explicitamente. O primeiro lote A pode usar v2 sem perder o histórico v1/rejeitado no fixture original. Não criar Gold ou Serving antes de uma necessidade de consumo definida.

## Regras e publicação propostas

1. Manter os bytes originais, origem, URL/params públicos, captura UTC, hash e versão do contrato. Falha HTTP não é dataset vazio e não substitui uma referência publicada. Cardinalidade 27 é a observação para o piloto, não uma constante imutável da API; uma mudança inesperada exige revisão do snapshot/contrato antes de publicar.
2. Manter CSV cadastral v1 e sua rejeição integral. Acrescentar em contrato próprio do relacionamento a validação de state_code existente no snapshot de UF escolhido. ZZ passa pelo formato de duas letras, mas deve falhar no relacionamento; isso não redefine retroativamente o contrato v1.
3. Conferir unicidade das chaves, linhas e siglas por artefato; nenhum cliente órfão, vínculo ambíguo ou divergência de região para o mesmo ID dentro do snapshot. Nenhum preenchimento automático de UF desconhecida.
4. Preparar/conferir os dois conjuntos antes de inserir dataset_release. No SQLite, a gravação local usa transação; em Delta, gravações entre tabelas não serão tratadas como transação única. A saída de consumo depende da publicação com IDs fixados, que só entra após reconciliação. Falha anterior deixa artefatos recuperáveis sem uma publicação inconsistente.
5. Replay do mesmo par de artefatos/contratos/referência reutiliza release_id, sem duplicação. A identidade usa fonte, referência, os dois artifact_id e o hash do conjunto de contratos, com serialização definida na implementação. UF nova não altera uma publicação antiga: exige uma publicação nova. Correção cadastral preserva o artefato/release anterior. Usar um único executor, sem prometer isolamento contra outro escritor.
6. Relatório distingue estágios. O quality da DATA-003 continua medindo publicação Bronze; não renomear seu significado para Silver. O relacionamento acrescentará contagens próprias, por exemplo silver_candidate_rows, silver_published_rows e silver_withheld_rows, além do motivo de recusa do release. Bronze pode conter cadastro sintaticamente válido cuja associação falhou; rejeição do relacionamento não apaga RAW/Bronze. A recusa integral ocorre na nova publicação, preservando a revisão válida anterior.

## Permissões, custo e entrega

| Ação | Alcance proposto |
|---|---|
| Pesquisa pública atual | GET sem login a documentação/API pública; concluído sem criar produto ou usar credenciais |
| Primeiro piloto local futuro | Arquivo próprio e biblioteca padrão; sem instalar banco/pacotes. Apresentar o modelo antes de implementar, preservando o banco/contrato/CSV existentes |
| Transferência/criação no Databricks | Exige autorização específica para OAuth e novos objetos/schema. A autorização delimitada da DATA-002 não concede acesso amplo nem criação destes novos objetos |
| Leitura de consumidores/Friedman | Sem exposição nesta etapa; grants, identidade de serviço e RLS permanecem fora do piloto |
| Publicação Git | Código/documentos pequenos, com verificações e CI, sob a autonomia já autorizada. JSON/CSV externo capturado e relatórios ficam fora do Git; não publicar dados reais ou credenciais |

Captura manual sob demanda, sem scheduler. Proposta de limite inicial de resposta pública: 256 KiB por captura e timeout de vinte segundos; o volume observado foi 2.446 bytes. Guardar poucos artefatos do piloto, sem gerar backfills ou réplicas por conveniência. No destino Free, usar somente o warehouse existente e encerrar o compute iniciado pela execução; cota indisponível significa interromper/retomar, sem upgrade. Nada nesta estimativa promete custo medido ou latência na conta; nenhuma execução remota ocorreu nesta entrega.

## Sequência de pequenas entregas e critérios

1. Esta entrega: publicar a proposta e a evidência da fonte. Revisão do executor: confirmar grão, chaves, temporalidade, distinção sintético/público, escopo e limites. Não equivale a revisão independente nem a aprovação de regras financeiras.
2. Próxima implementação proposta: lote A local, com captura limitada, contrato da UF/relacionamento, quatro tabelas e uma view. Testar vínculo dos três clientes, rejeição de UF inexistente/duplicada, snapshot indisponível sem substituir referência e replay/correção. A proposta de implementação só passa a escopo executável depois de apresentada e aceita; não tratar a documentação como autorização.
3. Depois de A: gerar B de forma determinística, 300 clientes x três referências; validar as 900 linhas históricas, três releases, 300 clientes distintos e recuperação após falha. Nova especificação curta delimitará arquivos/versão do gerador.
4. Após autorização específica: adaptar e provar o mesmo lote pequeno no Databricks, incluindo marcador dos objetos, reconciliação e parada do warehouse. Primeiro validar A; não enviar B automaticamente.
5. Evolução bancária: levantar com o responsável o que significam conta, movimento, titularidade, datas, sinais, estornos, saldo e origem dos requisitos. Somente então propor contas/movimentos/crédito ou fontes financeiras. Não derivar contratos individuais de agregados SGS/SCR.

Critérios desta proposta: fontes e limitações identificadas; dois lotes com datas/volumes distintos; cinco objetos propostos e cardinalidades; contrato antigo preservado; regra nova de relacionamento isolada; permissões/custo definidos como alcance; próximos passos sem confundir pesquisa, proposta, implementação e execução remota.

## Verificação e continuidade

Conferência documental em 10/12/2026: 18 Markdown, 98 links locais, UTF-8 e caracteres invisíveis conferidos; git diff --check zero. Comparação com a base pelo Git confirmou scripts, testes, contratos, DDL, fixtures, configuração e CI sem alteração. Não foi repetida a suíte local para edição somente documental. Quatro arquivos no escopo: esta especificação, AGENTS, README e continuidade da DATA-003. A evidência HTTP acima é pesquisa de fonte, não teste de pipeline.

Autoavaliação: grãos/cardinalidades, duas referências temporais, contagens A/B, distinção entre rejeição de CSV e de publicação, contrato anterior e limites de acesso conferidos. Foram separados os arquivos A/B para não contar o lote inicial como parte das 900 linhas de B. Sem revisão independente. Não há evidência de capacidade, permissões ou desempenho dos novos objetos no Databricks.

Publicação da proposta no [PR #7](https://github.com/Henri-fernandes/banking-data-platform/pull/7), branch docs/related-customer-base-proposal. O conteúdo inicial foi registrado no commit d709635f3068c1ebc1e0da28b9320381016f1281. O PR reúne os checks do head final e a referência ao merge; o CI verifica regressão da base existente, não valida um pipeline ainda não implementado.

Estado: proposta publicada para apresentação e próxima implementação; nenhum dos novos objetos existe como resultado desta entrega. Handoff: integração documental condicionada a CI aprovado no head atual; a próxima ação de produto é o lote A local após a apresentação/aceite do recorte. Prioridade cadastral e volumes são recomendações técnicas, sem definição de requisitos financeiros.

Continuidade: PR #7 integrado em d65779a76f65ca9b393331cfb969e0ddae051461; CI push 48634650138 aprovou 54 testes, zero skips. Após a apresentação e o pedido de avanço do responsável, a [DATA-005](0009-local-customer-geography.md) implementou/executou o lote A local em banco próprio. Lote B, novos objetos no Databricks e requisitos bancários continuam fora desse avanço.
