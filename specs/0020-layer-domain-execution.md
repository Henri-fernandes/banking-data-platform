# DATA-016: execução do layout por camada/domínio

Data: 14/12/2026. Base: 5407feb326e5093d6f18db7cc173bb0e3e468959, PR #19 integrado, CI push 49325438831: 119 testes, zero skips.

## Autorização e recorte

O responsável respondeu "avance" ao pedido específico de usar OAuth pessoal/warehouse Free existentes para criar bronze e silver, cinco schemas, quatro tabelas e uma view e carregar os 900 registros nos nomes em português, preservando os objetos atuais, sem upgrade e parando o warehouse ao final se estava parado. A autorização cobre a execução do plano preparado na [DATA-015](0019-layer-domain-loader-preparation.md) e o acompanhamento/reconciliação/encerramento necessários; não autoriza Gold, grants, storage externo, novo compute, instalação, alteração dos lotes existentes ou mudança de regras financeiras.

Plano aprovado: dc0738997151ae265669833e4366b4c84524e509c3fead21fe0939bc22350104. Origem: SQLite B validado somente leitura; raw precisa existir e corresponder ao teste da DATA-013. Destinos/conteúdo no [guia](../docs/layer-domain-migration.md): raw.ingestao.artefato (4), bronze.referencia.uf (27), bronze.cadastro.cliente (900), silver.controle.publicacao (3) e silver.cadastro.cliente_uf (view, 900). Referências cadastrais: 31/01, 28/02 e 31/03/2026, 300 clientes distintos. Dados/contratos/IDs/bytes originais preservados.

## Execução e critérios

1. Conferir Git, fonte/DDL/layout/dependências e reconstruir o plano sem rede em saída própria. Exigir o hash aprovado antes de instanciar transporte; preservar arquivos/ambiente anteriores por SHA-256.
2. Usar CLI já existente, sem extrair tokens; confirmar host/identidade e warehouse Free 2X-Small/serverless em estado estável. Preflight de propriedade/comentários/marcadores/assinaturas e conteúdo antes de qualquer mutação. Erro ou colisão não autoriza adoção, grants ou fallback de arquitetura.
3. Executar somente os destinos do plano: criar quando ausentes, conferir recursos, publicar fontes pending, reconciliar, promover RAW, conferir novamente e publicar releases. Comparar todos os campos e view integral; replay completo sem escrita de dados. Nenhum SQL aos namespaces atuais workspace.bdp_customer_scale, bdp_customer_pilot ou bdp_fixture.
4. Salvar checkpoint operacional sanitizado a cada etapa/declaração e IDs retornados em arquivo local privado ignorado. Um wrapper operacional pode observar o transporte para registrar progresso/diagnóstico, sem reescrever SQL, dados, plano ou fonte. Não repetir sessão com resultado desconhecido; consultar estado/recursos antes de decidir retomada. Registrar falhas e limites sem transformá-los em prova de sucesso.
5. Acompanhar/cancelar declaração pendente em erro e restaurar o estado do warehouse conforme o plano; estado STOPPED precisa de GET confirmatório. Não confundir solicitação aceita com parada concluída. Preservar recursos válidos se houver falha, sem DROP/REPLACE automático.
6. Registrar comandos/resultados sanitizados, data/versão, contagens e limites. Atualizar guia, README, arquitetura, continuidade e AGENTS conforme observado. Se houver correção de código/testes necessária dentro do mesmo recorte, verificar e reconstruir plano antes de retomar, sem ampliar recursos/custos/credenciais. Para prosa, conferir UTF-8/LF/links/escopo e git diff --check; integração com CI do head/main, fluxo Git autônomo vigente.

Aceite: identidade/host/compute conferidos; metadata compatível; conteúdo exato dos cinco objetos e replay reconciliados; parada confirmada quando devida; artefatos anteriores/ambiente preservados e evidência de versão/limites. Um escritor, sem transação entre catálogos ou snapshot isolado entre páginas. Autoavaliação do executor, sem revisão independente. Não alegar governança/RLS, identidade de serviço ou transição dos consumidores antigos.

O plano acima foi definido antes da execução. As observações e o resultado comprovado estão registrados a seguir.

## Observações iniciais

O plano foi reconstruído localmente e comparado em sua representação canônica UTF-8 ao arquivo aprovado, com o mesmo hash lógico dc0738997151ae265669833e4366b4c84524e509c3fead21fe0939bc22350104 e 15 dependências idênticas. Hash do executor: 660906e8fc4a5329f9081b5c3b97289d0c4310865a5c22e6cc47fa5825b21958. A primeira comparação auxiliar usou leitura de JSON sem encoding explícito e divergiu nos acentos; a leitura UTF-8 corrigiu a comparação, sem alterar arquivo, plano ou código. Nenhuma chamada de conta havia sido feita nesse ponto.

Em 14/12/2026, às 12:58:37 de São Paulo (15:58:37 UTC), `.\.venv\Scripts\python.exe -B artifacts/data016_execute_observed.py --execute ... --expected-plan-sha256 dc0738997151ae265669833e4366b4c84524e509c3fead21fe0939bc22350104` iniciou o executor original com observação do transporte. O wrapper não reescreve SQL/parâmetros nem modifica fonte/dependências. Perfil/host esperado e identidade ativa confirmados; warehouse Free existente inicialmente STOPPED.

Preflight confirmou raw compatível e ausência dos destinos novos. Foram executados 12 CREATE: dois catálogos, cinco schemas, quatro tabelas Delta gerenciadas e a view. A nova conferência confirmou nomes/owner/comentários dos namespaces, marcadores das tabelas, 31 campos físicos/tipos/nulabilidade e definição/12 campos da view. A carga iniciou depois dessa conferência. Nenhuma afirmação de 900 linhas publicadas é feita por esta observação inicial; o resultado final e replay devem vir abaixo.

Checkpoint sanitizado em artifacts/data016-execution-attempt1.json; IDs retornados e texto de declarações sem parâmetros em arquivo privado ignorado para recuperação. O campo last_statement_state desse checkpoint é a resposta inicial do POST, não a última consulta de status; sql_completed só avança depois de o executor confirmar SUCCEEDED. Preservação inicial: 58 artefatos anteriores identificados por SHA-256 em artifacts/data016-preservation-baseline.json. Leituras locais/queries de demonstração preparadas nesta entrega não autorizam outra gravação remota.

## Resultado comprovado

Execução única concluída em 14/12/2026 às 13:16:59 de São Paulo (16:16:59 UTC), retorno 0. O código/DDL/layout/dependências do plano aprovado permaneceram sem alteração. As 414 chamadas SQL do executor concluíram, com 414 IDs retornados distintos: 12 CREATE, 98 MERGE, um UPDATE e 303 SELECT. O replay corresponde às últimas 127 declarações, todas SELECT; nenhum CREATE/MERGE/UPDATE foi emitido nessa etapa. Não houve falha, cancelamento ou segunda carga nesta execução.

| Objeto criado | Natureza | Conteúdo integral reconciliado |
|---|---|---:|
| raw.ingestao.artefato | Delta gerenciada | 4 originais |
| bronze.referencia.uf | Delta gerenciada | 27 UFs |
| bronze.cadastro.cliente | Delta gerenciada | 900 cadastros |
| silver.controle.publicacao | Delta gerenciada | 3 publicações |
| silver.cadastro.cliente_uf | View | 900 linhas |

Primeira carga e replay corresponderam integralmente aos valores esperados, incluindo bytes, IDs, hashes, manifestos, tipos normalizados e todas as colunas da Silver. São 300 clientes distintos, repetidos nas três referências, 300 registros em cada data. As contagens decorrem da igualdade de todas as linhas/campos com o snapshot; os SELECTs agregados de exemplo não foram executados na conta para obter esses números. A prova cobre agora o DDL/SQL real e o fluxo normal de publicação/replay desse plano; falha/retomada e concorrência continuam com o alcance local/simulado da DATA-015.

O warehouse Free existente começou STOPPED e terminou STOPPED confirmado por GET pelo próprio executor. Foram registradas duas leituras de estado (inicial e final), sem alteração de configuração/compute. Não houve upgrade, instalação, nova credencial, grant, storage externo, Gold, DROP/REPLACE ou SQL nos lotes anteriores. Sua preservação remota decorre do escopo das declarações, não de nova auditoria de conteúdo na conta. Consumidores/leitores/escritores antigos não foram redirecionados; o layout novo foi publicado em paralelo.

Relatório original em artifacts/databricks_layer_domain_scale_report.json, SHA-256 eebde1aa656748e0dd9711fccaf55d7fef4b0b61b47a324ef66f2564c8406983. Evidência sanitizada em artifacts/data016-layer-domain-execution-evidence.json; IDs e detalhes privados permanecem ignorados pelo Git. O relatório first_load/replay contém as contagens esperadas somente após as comparações integrais passarem; não interpretar esses campos isoladamente como consultas COUNT executadas.

O [kit de três consultas em português](../sql/databricks/005_layer_domain_queries.sql) foi conferido por `.\.venv\Scripts\python.exe -B -` com SQLite B em mode=ro/query_only=ON e projeções de aliases. Retorno 0: três linhas de volume com 300 registros/clientes por data, amostra de 20 e três publicações de linhagem. Banco idêntico por SHA-256; hash do kit da7abd8f076dba4629196c50b4ff023c9cf836b20e735d88c3ebfc21e76bbf2c. Exemplos não submetidos ao Databricks nesta entrega; a evidência remota é a reconciliação integral acima. Nenhum teste unitário novo ou mudança do executor foi necessário.

Estado: lote B publicado no layout em português, carga/replay reais reconciliados e warehouse STOPPED. Próximo passo permitido: explorar o layout publicado e preparar contratos/consultas de consumo conforme necessidades recebidas. Novos produtos financeiros, Gold, grants e transição/desativação dos antigos dependem de escopo/requisitos próprios. Autoavaliação do executor, sem revisão independente; mantém-se o limite de um escritor e ausência de transação entre catálogos.

## Verificação e continuidade

`.\.venv\Scripts\python.exe -B -` conferiu nove arquivos da entrega em UTF-8/LF, 34 Markdown e 185 links locais, escopo, ausência dos padrões privados conhecidos e git diff --check, retorno 0. Os 58 artefatos anteriores e os 861 arquivos da .venv permaneceram idênticos por SHA-256; agregado do ambiente de17f78ed3c733f1bd8ce361588d6fec3d613bd49ee3850532b222a446bcb9f9. Todas as 15 dependências do plano aprovado continuam com os mesmos hashes, incluindo código, mapeamento, contratos, DDL e semente. Evidência/hashes documentais em artifacts/data016-doc-verification.json.

Somente documentação e um kit de SELECTs novos serão versionados nesta entrega; nenhuma alteração de bootstrap/verificador/testes, carregador, DDL ou dados anteriores. A suíte local geral não foi repetida por prosa/consultas de leitura; o kit recebeu a verificação SQLite específica descrita acima. Integrar após CI do head final e registrar também run/SHA da main no PR, sem tratar CI como prova da conta. Autoavaliação, sem revisão independente. Os novos objetos já foram criados/carregados pela execução autorizada; um rollback documental não os remove. Preservar branch/histórico e recursos, sem DROP automático.

Publicação: [PR #20](https://github.com/Henri-fernandes/banking-data-platform/pull/20), branch docs/layer-domain-execution, evidências/guia/consultas no commit b4b57752ffcef9153d03b89b8b9378215199fc40. Esta atualização de continuidade não altera o executor, o plano ou os dados reconciliados. O corpo do PR registrará os runs/SHAs efetivamente verificados no head final e na main integrada. Até encerrar a integração, apenas acompanhamento Git autorizado; nenhuma nova sessão Databricks ou remoção de recursos por consequência do merge.
