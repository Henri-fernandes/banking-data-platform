# DATA-009: preparação Databricks do lote B

Data: 10/12/2026. Base: 3737e93cffd131aa176cde372a34709bc2e68453, DATA-008 integrada no [PR #11](https://github.com/Henri-fernandes/banking-data-platform/pull/11); CI push 48692744207 aprovou 88 testes, zero skips.

## Objetivo e autorização

Após a carga real do lote A, o responsável confirmou "sim" para avançar na preparação dos 300 clientes. A autonomia das primeiras versões permite especificar, implementar, verificar e publicar esta extensão delimitada. O destino proposto é workspace.bdp_customer_scale, separado de bdp_customer_pilot/bdp_fixture. Nenhuma consulta OAuth/conta, criação remota, instalação ou custo adicional está autorizada nesta etapa. A autorização DATA-008 foi somente para o A.

Reutilizar o lote B local da [DATA-006](0010-local-customer-geography-scale.md): quatro RAW, 27 UFs, 900 linhas Bronze e Silver, três releases, 300 clientes distintos; 300 em cada referência de 31/01, 28/02 e 31/03/2026. As escolhas sintéticas e os contratos não mudam. O snapshot IBGE de dezembro contextualiza o cadastro, sem afirmar geografia histórica de janeiro/março.

## Decisões e plano

1. Estender scripts/databricks_customer_geography.py com --cohort scale, preservando pilot como padrão e o comportamento cadastral do A. Reutilizar o DDL existente, substituindo somente o namespace validado por uma escolha interna fixa. Não alterar o arquivo SQL, transporte compartilhado, contratos, gerador, fixtures ou CI.
2. Abrir o SQLite B somente leitura; validar application_id, versão, schema, integridade/FKs e metadados. Reconstruir a coorte em SQLite em memória com o gerador versionado e os bytes UF do snapshot; comparar fontes, identidades, contratos, cada registro e Silver. Os horários locais de captura/publicação são preservados e validados como timestamps, mas não precisam coincidir com os gerados durante a reconstrução. Recusar A, referências/revisões extras, payloads ou relacionamentos divergentes.
3. O plano determinístico fixa cohort/schema, código/DDL, hashes do produtor/configuração/semente, conteúdo completo e SQL parametrizado. Usar arquivos B separados para plano/relatório. Não aceitar plano externo como programa nem sobrescrever entradas ou evidência de outro pipeline. A comparação com --expected-plan-sha256 precede autenticação.
4. RAW B será enviado um artefato por MERGE; UF/cliente continuam em blocos de dez. Promoção RAW referencia os quatro IDs; um MERGE publica os três releases somente depois de todas as fontes exatas/publicadas. Não há transação entre tabelas. Release já existente exige conjunto inteiro e coerente; recusar publicação parcial/divergente, sem reparo silencioso.
5. Leitura B usa páginas ordenadas por todas as colunas, LIMIT 25/OFFSET interno; RAW usa uma linha por página para limitar bytes. Página maior que o limite ou total superior ao esperado é erro. Conferir todas as linhas como multiconjunto, detectando divergências/duplicatas. Truncamento continua recusado pelo Client de 50 linhas/20.000 bytes; não aumentar limites de transporte. Não prometer snapshot ou isolamento entre páginas na presença de outro escritor.
6. Replay de uma publicação completa apenas reconcilia e retorna; não reenviar MERGEs que não mudariam dados. Preparação e execução continuam separadas por --execute, perfil/host/warehouse explícitos e hash do plano revisado. Cleanup/cancelamento continuam os existentes, sem nova configuração de compute.
7. Testes primeiro: snapshot B somente leitura/reconstrução e rejeições, plano/namespace/comandos limitados, geração sem autenticação, paginação completa e duplicatas entre páginas, falha antes de release/retomada/replay, dados/metadados divergentes, ausência de escrita de relatório após erro e regressão do A. Usar SQLite real e transporte simulado, sem parser Spark ou conta.
8. Preparar duas vezes o plano do B real com Client e rede bloqueados; conferir determinismo, tamanho de comando Windows e páginas esperadas, arquivos A/B/cache/evidências anteriores e .venv preservados. Executar scripts/verify.py; publicar e integrar após CI do head atual, registrando CI da main no PR.

Aceite: AC-01 coorte B integral e proveniência reproduzíveis; AC-02 isolamento do A e padrão preservado; AC-03 plano puro/limitado e caminho de execução explícito; AC-04 leitura integral paginada com divergência/duplicatas recusadas; AC-05 publicação/replay/falhas exercitados por simulação; AC-06 arquivos/ambiente preservados e limites/continuidade registrados. Não equivale a prova de capacidade distribuída ou execução remota do B.

Arquivos: carregador existente, teste B novo, AGENTS, README, arquitetura/desenvolvimento, continuidade DATA-008 e esta especificação. Revisão do próprio executor, sem revisão independente. A autonomia vigente dispensa novo pedido de aprovação para esta preparação; OAuth/novos objetos serão submetidos em pedido concreto após a entrega.

## Evidências

Execução offline em 10/12/2026, Windows/CPython 3.12.10, branch feat/databricks-scale-preparation sobre a base acima. Revisão pelo executor, sem revisão independente.

| Comando/ensaio | Resultado observado |
|---|---|
| scripts/verify.py pelo Python do projeto com -B | Retorno 0, 97 testes descobertos/executados: 96 aprovados e um skip de symlink por WinError 1314 local; nove testes B aprovados |
| --cohort scale com base B real, duas vezes | Retorno 0; arquivos de plano e resumos idênticos, Client/urlopen/socket bloqueados, sem CLI/OAuth/rede |
| Plano concreto | workspace.bdp_customer_scale, quatro RAW, 27 UFs, 900 cadastros, três releases, 900 linhas Silver, 300 clientes distintos; seis DDLs, 97 MERGEs de estágio, uma promoção, um MERGE de três releases |
| Tamanho local/comandos | Plano de 1.238.077 bytes; maior linha Windows compilada com o caminho do CLI existente e warehouse fictício: 8.098 caracteres, abaixo da margem de 24.000 adotada no teste |
| Páginas de dados esperadas serializadas | RAW 6.318 bytes; UF 2.726; clientes 2.475; releases 2.271; Silver 7.026. Arrays locais ordenados pelas colunas da consulta, sem manifest/resposta real da API; truncamento continua tratado como erro |
| Fluxo paginado simulado | SQLite real executou ordenação/LIMIT/OFFSET; todas as 900 linhas conferidas, duplicata/substituição/ausência após a primeira página recusadas, página excessiva recusada |
| Publicação simulada | Falha em Bronze não publicou release; retomada completou os três; replay completo não emitiu MERGE/UPDATE; release parcial divergente recusado |
| Padrão A preservado | Plano reconstruído do A real tem os mesmos dados/SQL do plano histórico, excluindo apenas hashes do código/plano e novo campo cohort. Nenhum arquivo A foi substituído nem houve nova execução remota |
| Preservação | Doze arquivos de entrada/evidência anteriores idênticos por SHA-256; 861 arquivos da .venv inalterados. DDL, transporte compartilhado, gerador, contratos, fixtures e CI sem diff |
| Documentação | 23 Markdown, 126 links locais existentes; oito arquivos da entrega UTF-8/LF, sintaxe Python e git diff --check aprovados; literais privados conhecidos ausentes |

O verificador foi chamado com `.\.venv\Scripts\python.exe -B scripts/verify.py` por subprocesso; PYTHONIOENCODING=utf-8 somente no processo de captura do log, sem configuração persistente. O primeiro wrapper de captura encontrou saída Windows em outra codificação e não estabeleceu resultado; a captura final acima leu todo o log e o código de saída. Não houve alteração no verificador ou nos testes anteriores.

TDD: o teste inicial do B falhou pela ausência do argumento cohort; passou após a extensão. A geração real repetida revelou que o plano maior era escrito, mas recusado pelo limite de 512 KiB ao ser relido. A regressão reproduziu essa falha; a correção aceita até 2 MiB somente para a saída local do plano B. Teste de arquivo excessivo confirma recusa antes da autenticação, preservando seu conteúdo. Não ampliar limites da captura pública ou da API para contornar o problema.

Versão verificada:

| Arquivo | SHA-256 |
|---|---|
| scripts/databricks_customer_geography.py | c9b1cc6794444268cffb765c219ebb13a460e0bb4d4799f67ca95b34cca958e0 |
| tests/test_databricks_customer_geography_scale.py | 46a1fe6341ec601ddbf6d43c3b7fb0847b73a0916aba309f9fae751776670254 |
| sql/databricks/002_customer_geography.sql (inalterado) | 8bd62af8ce0d28c77b6a56067da10efb0bd6ab6c11993cb62136cc70fa8d3c15 |

Plano em artifacts/databricks_customer_geography_scale_plan.json, SHA-256 lógico `51ea7927d97fdfd4e949cae88bc8418d5e613dcc4dc82da7041374c4f82aa6f7`. A evidência artifacts/databricks_customer_geography_scale_preparation_evidence.json registra volumes, tamanhos e hashes dos doze arquivos preservados. O log local está em artifacts/data009-verify-local.log. Esses arquivos são ignorados pelo Git. Planos históricos A mantêm seu hash da versão executada; qualquer execução com código novo exige reconstruir/revisar o plano correspondente.

Fonte oficial consultada em 10/12/2026: [OFFSET no Databricks SQL](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-offset). A documentação confirma a paginação com ORDER BY/LIMIT e informa que linhas ignoradas continuam sendo processadas; não recomendar essa demonstração como solução para consultas pesadas. A consulta documental não acessou a conta.

AC-01 a AC-06 atendidos no alcance offline/simulado. DDL e projeções herdadas do A têm prova remota na versão anterior; o novo destino B, as páginas no Spark, a publicação conjunta de três releases, permissões e cota dessa execução não foram testados na conta. Snapshot em memória e paginação SQLite são reais; transporte/metadados/MERGE/falhas remotos são simulados. Não há prova de isolamento entre páginas ou de múltiplos escritores.

Publicação: [PR #12](https://github.com/Henri-fernandes/banking-data-platform/pull/12), branch feat/databricks-scale-preparation, implementação fa039371004b428ee56375f80cd09daca4e97c8b. Esta atualização documental preserva os hashes verificados. O PR reúne CI do head final e da main integrada, quando disponíveis; a preparação real continua evidência local separada dos testes de CI.

Estado: preparação B implementada/verificada e publicada no PR #12; execução remota pendente. Handoff: integrar somente com CI aprovado no head atual e registrar resultado no PR, preservando branch/histórico. Em seguida apresentar o pedido concreto abaixo. Não iniciar carga remota nesta entrega.

## Próxima autorização necessária

Solicitar autorização para usar o OAuth pessoal existente e criar/carregar somente workspace.bdp_customer_scale: quatro tabelas Delta e uma view, quatro artefatos RAW, 27 UFs, 300 clientes em cada uma das três referências (900 registros), três releases. Usar o warehouse Free existente sem upgrade, instalação ou grants; conferir carga/replay, tentar encerrar se inicialmente STOPPED e salvar evidência. Preservar bdp_customer_pilot/bdp_fixture e arquivos locais. Cota/permissão insuficiente exige registrar e parar, sem ampliar custo. AGENTS exige autorização específica de credenciais/infraestrutura; a autorização anterior e esta preparação não abrangem a carga B.

Continuidade: PR #12 integrado em b6e6321e07e711c7dc66e6cae914202f7e745d81; [CI push 48695087671](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48695087671) aprovou 97 testes, zero skips. Em 11/12/2026, o responsável respondeu "sim" ao pedido específico de OAuth e criação/carga do B. A [DATA-010](0014-databricks-scale-execution.md) registra essa execução autorizada; a prova offline desta especificação mantém seu alcance original.
