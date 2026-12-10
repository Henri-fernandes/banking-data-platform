# DATA-002: materialização do fixture no Databricks Free

Data: 10/12/2026. Base: 81224c0, PR #4 integrado e CI main aprovado no run 48562144838. Estado: implementação e execução real verificadas; publicação Git rastreada pelo [PR #5](https://github.com/Henri-fernandes/banking-data-platform/pull/5).

## Autorização e escopo

O responsável respondeu “sim” ao uso do OAuth pessoal existente para criar e carregar o lote da DATA-001 na conta Free. A autorização cobre metadados necessários do workspace/catalog/warehouse, schema bdp_fixture, raw_artifact, bronze_customer_reference e bronze_customer_current, usando os três CSV sintéticos já versionados. Não cobre grants, mudanças de tamanho/plano, outras bases ou regras financeiras. O avanço e o fluxo Git das primeiras versões continuam autônomos.

Preflight real: o perfil aponta para o workspace autorizado. A primeira tentativa de identidade falhou porque o CLI não renovou o OAuth e indicou login. O login oficial do mesmo perfil foi concluído; identidade ativa e warehouse serverless 2X-Small confirmados, inicialmente STOPPED, auto-stop de dez minutos. Nenhuma credencial foi exibida ou copiada. A primeira checagem esperava um rótulo textual Host: que esta versão do CLI não usa; a conferência passou a comparar o hostname efetivamente descrito, sem relaxar o destino autorizado.

Não existe CLI no PATH. O executável oficial já existente foi usado como ferramenta externa, por caminho de runtime; nenhum arquivo/ambiente do Friedman é importado pelo produto ou modificado. O carregador recebe --cli e pode usar qualquer instalação compatível do CLI. Não instala pacotes nem lê/exibe tokens; delega OAuth ao CLI com perfil explícito.

## Protocolo da carga

1. Validar o snapshot SQLite local contra os três fixtures versionados: identidade, hash, bytes, fonte/data, revisão, status e registros. Recusar conteúdo fora do lote autorizado antes de autenticar/enviar.
2. Confirmar host do perfil, usuário ativo e o warehouse existente 2X-Small serverless; resolver o catálogo atual por consulta limitada. Nomes de catálogo são validados como identificadores simples; schema e objetos são fixos.
3. Inspecionar o namespace e recusar objetos não esperados ou tabelas existentes sem o marcador de versão do fixture. Conferir colunas e definição da view antes de reutilizar objetos. Não apagar ou substituir tabelas.
4. Executar o DDL versionado no catálogo escolhido. Raw e Bronze são Delta; o marcador bdp.fixture.version=1 permite identificar as tabelas desta rotina. Não supor enforcement de PK/FK na conta.
5. MERGE dos três artefatos por artifact_id: válidos entram em pending, rejeitado em rejected. MERGE de seis registros Bronze por artefato/cliente. Conferir bytes/hashes e conteúdo exato antes de promover os dois artefatos válidos a published. A view só mostra published. Essas operações não são uma transação entre tabelas; pending é a barreira de publicação e permite retomada.
6. Repetir a carga e comparar conteúdo/contagens, demonstrando idempotência lógica. Verificar três artefatos, seis registros históricos e três atuais da revisão 2; zero registros Bronze do artefato rejeitado, órfãos ou chaves duplicadas.
7. Consultas limitadas, deadline e cancelamento. Parar apenas o warehouse encontrado inicialmente STOPPED e usado por esta rotina; não mudar configurações. Guardar relatório sanitizado em artifacts/, ignorado pelo Git.

## Arquivos e verificações

- scripts/databricks_customer_fixture.py: CLI/perfil explícitos, execução limitada da Statement Execution API via CLI, snapshot autorizado e protocolo remoto.
- tests/test_databricks_customer_fixture.py: transporte simulado para timeout/limites e falhas; snapshot local real para conteúdo/hash/alteração indevida. Nenhum login ou serviço remoto na suíte.
- sql/databricks/001_customer_fixture.sql: marcador das tabelas e comentário de uso; tipos já propostos na DATA-001.
- README, desenvolvimento, arquitetura, AGENTS e especificações DATA-001/DATA-002: alcance executado e pendências.

Critérios: AC-01 recusar snapshot fora do lote e host/warehouse incompatíveis; AC-02 criar/reutilizar apenas os objetos previstos; AC-03 conteúdo e hashes corretos, rejeitado sem Bronze; AC-04 replay lógico sem duplicação; AC-05 timeout cancela statement e erro impede publicação; AC-06 warehouse devolvido a STOPPED quando iniciado pela rotina, sem instalação ou vazamento de credenciais; AC-07 testes locais e execução real identificados separadamente.

Fontes consultadas em 10/12/2026: [CLI auth](https://docs.databricks.com/aws/en/dev-tools/cli/reference/auth-commands), [Statement Execution](https://docs.databricks.com/api/statement-execution/v1/execute-statement), [warehouse](https://docs.databricks.com/api/warehouses/v1/get-warehouse). A API aceita parâmetros nomeados e cancelamento; a capacidade real de criar objetos e publicar será conferida nesta conta, sem inferência a partir da documentação.

## Evidências da execução

Comandos com `.\.venv\Scripts\python.exe -B`, Windows e CPython 3.12.10:

| Comando/ensaio | Resultado e alcance |
|---|---|
| -m unittest discover -s tests -p test_databricks_customer_fixture.py | 14 testes aprovados. SQLite temporário real para snapshot; transporte/timeout/host/objetos/parada simulados, sem autenticação na suíte |
| scripts/verify.py, versão final | 41 descobertos/executados; 40 aprovados e um skipped por WinError 1314 no symlink real; retorno zero |
| scripts/databricks_customer_fixture.py --cli caminho-runtime --profile perfil-autorizado --host host-autorizado --warehouse warehouse-existente | Retorno zero na conta Free; 29 statements bem-sucedidos na retomada/carga/replay; relatório local sanitizado e ignorado pelo Git |
| Criação/inspeção remota | Catálogo workspace, schema bdp_fixture; raw_artifact e bronze_customer_reference MANAGED/Delta, marcador de versão, colunas/nulabilidade e definição da view conferidos |
| Reconciliação antes/depois de publicar | Bytes SHA-256 e metadados dos três artefatos iguais ao snapshot; seis linhas Bronze exatas, sem duplicadas, órfãs ou registro do rejeitado; view com os três clientes da revisão 2, DEMO-003 em RJ |
| Replay remoto | RAW 3, Bronze 6 e atuais 3 nas duas passagens, com comparação integral de conteúdo em ambas; idempotência lógica, sem afirmar igualdade física dos arquivos/versões Delta |
| Encerramento remoto | Warehouse inicialmente STOPPED, ativado pelas consultas e confirmado STOPPED ao fim; tamanho, auto-stop e plano preservados |
| Ambiente local | 861 arquivos e 12.024.634 bytes na .venv; nenhum arquivo com mtime posterior a 30/11/2026; nenhum pacote instalado/copiado ou configuração global alterada |
| Documentação e escopo | 16 Markdown, 88 links locais e UTF-8 conferidos; Python/SQL novos em LF e sintaxe Python válida; nove arquivos no escopo, saída artifacts/ ignorada; git diff --check zero |

O relatório em artifacts/databricks_customer_fixture_report.json identifica os statements, catálogo, contagens e instante 2026-12-10T14:20:00.430461+00:00. Não contém token, e-mail, hostname ou caminho privado do CLI. A documentação pública não depende desse relatório para executar o protocolo; ele é evidência local da conta, não teste de CI.

TDD: os testes iniciais falharam pela ausência do módulo. Um teste de adulteração tentou violar o CHECK de tamanho antes de alcançar o carregador; foi corrigido para modificar payload e byte_count em uma cópia fechada do banco. Os testes seguintes exercitaram a recusa do snapshot, timeout/cancelamento, resultado truncado, falha sem exposição de mensagem, host errado, bloqueio de publicação, marcador de objeto, parâmetros e parada condicional.

A primeira execução real criou os objetos e fez os MERGEs, mas a reconciliação recusou o Base64 MIME com quebras de linha retornado pelo Spark. O teste de regressão reproduziu o erro antes da correção; agora somente CR/LF da representação são removidos, e os bytes decodificados continuam sujeitos a hash e comparação exata. Referência: [base64 no Databricks](https://docs.databricks.com/aws/en/sql/language-manual/functions/base64).

Nessa falha, o pedido de parada via chamada genérica sem corpo não foi seguido de STOPPED dentro de 60 segundos. Uma inspeção confirmou RUNNING; o comando nativo warehouses stop --no-wait retornou e a inspeção seguinte confirmou STOPPED. Não foi determinada a causa interna da diferença. A rotina passou a usar o comando nativo, tratar falha de limpeza sem traceback e enviar corpo JSON vazio explícito em POST sem parâmetros. O teste de cancelamento permanece simulado; não foi induzida consulta remota longa para testá-lo.

A retomada real encontrou dois artefatos pending, um rejected e zero linhas na view antes de qualquer promoção. O mesmo lote foi reconciliado, publicado e repetido com sucesso. Isso demonstra retomada da falha de validação anterior e a barreira de publicação nesse caso; não demonstra todas as falhas de rede ou isolamento contra outro escritor. Não há transação entre tabelas nem execução concorrente suportada.

| Arquivo | SHA-256 verificado |
|---|---|
| scripts/databricks_customer_fixture.py | a01f74825aa3e4659fa62a8436c08b4c87b67ddfdaced88cb6ba9130f055ae95 |
| tests/test_databricks_customer_fixture.py | cf1a9bcb7bffb00078afc7aafa7908f57e8629861649e8c0c412b149aade705a |
| sql/databricks/001_customer_fixture.sql | 9104470ad6e34546ba507557a45c128fedfec8c244302e60e31721f7e10440f6 |

AC-01 a AC-07 atendidos no alcance acima: código, simulações e execução real estão distinguidos. Autoavaliação pelo executor; não houve revisão técnica independente. Grants, RLS, identidade de serviço, fonte pública, regras financeiras, escala e concorrência continuam sem implementação/prova nesta entrega. Nenhum dado ou arquivo do Friedman foi modificado/importado.

Publicação: código no commit ed03ef0edcbf60752c0b1d74fbca2fff3af87efd, branch feat/databricks-customer-fixture, PR #5. O [CI 48616422943](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/48616422943), evento pull_request desse head, aprovou 41 testes, zero skips, em CPython 3.12.10. O checkout executou o merge de teste 4633e28 com a base 81224c0; isso não é apresentado como prova do futuro commit integrado. O PR mantém os checks dos heads seguintes e a referência ao merge efetivo; a atualização documental não altera os três hashes de implementação registrados acima.

Handoff: a integração pelo PR #5 exige CI aprovado para seu head atual. Próximo avanço técnico permitido: especificar o contrato executável do fixture já existente e sua qualidade, sem ampliar volume, fontes financeiras ou permissões por inferência. O uso futuro de uma nova fonte exige autoria/versionamento do requisito e avaliação de licença; a autorização OAuth desta entrega cobre o lote e os objetos descritos, não acesso amplo à conta.

Continuidade: PR #5 integrado em a636f5fe0df22f8b51d85e63edb1fa1b5d8d0d7a; CI push 48616877173 aprovou 41 testes, zero skips. A [DATA-003](0007-customer-contract-quality.md) passa a centralizar as regras cadastrais e acrescentar qualidade aos relatórios, sem executar novamente na conta ou alterar os objetos remotos desta evidência.
