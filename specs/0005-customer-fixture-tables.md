# DATA-001: primeiras tabelas e lote cadastral técnico

Data: 10/12/2026. Autoria: engenharia assistida por Codex. Base: 7a80fd9, PR #3 integrado. Estado: tabelas e carga locais implementadas e verificadas; DDL Databricks preparado, sem execução remota; não define regras de crédito.

## Autorização e objetivo

O responsável autorizou avançar nas primeiras versões sem confirmações a cada etapa, incluindo o fluxo Git, e pediu prioridade para construir tabelas. Esta entrega apresenta o modelo abaixo antes da implementação e demonstra um primeiro lote pequeno. Mantém custo adicional zero, preserva Friedman V1 e não acessa credenciais ou recursos remotos.

Para trabalhar sem instalar banco ou biblioteca, a execução inicial usa sqlite3 da biblioteca padrão do Python. Um DDL separado prepara o mesmo modelo estrutural para Databricks Delta; sua execução na conta permanece pendente de autorização específica de OAuth e criação de recursos. A prova local não atesta equivalência de transações, tipos ou permissões no Databricks.

## Modelo e fontes

Fonte implementada: CSV sintético deste repositório, sem nomes, CPF/CNPJ ou dados reais. Três identificadores DEMO, tipo PF/PJ e UF; esses tipos já pertencem ao contexto recebido do projeto. Nenhuma taxa, saldo, atraso ou indicador é gerado. Data de referência técnica: 31/01/2026; não define período da futura carteira. Volume: três cadastros por versão válida, uma correção de UF em v2 e um arquivo inválido para testar rejeição.

| Objeto | Grão e relacionamento | Regras de engenharia |
|---|---|---|
| raw_artifact | Uma versão distinta de bytes por fonte/data de referência | ID determinístico, SHA-256, bytes originais, tamanho, revisão crescente, instante UTC e status published/rejected |
| bronze_customer_reference | Um customer_id por artifact_id | FK local para RAW; número de linha único no artefato; ID DEMO, tipo PF/PJ e UF com dois caracteres maiúsculos |
| bronze_customer_current, view | Cadastros da maior revisão publicada por fonte/data | Revisão rejeitada não substitui a anterior; não há cópia Gold/Silver |

Fonte pública candidata para uma entrega posterior: SGS/SCR do Banco Central em tabelas separadas da simulação, conforme a arquitetura existente. Não baixar ou converter agregados públicos em contratos individuais nesta entrega; prioridade, licença, unidade e transformação exigirão contrato próprio. Isso não foi tratado como fonte já ingerida.

Arquivos repetidos na mesma fonte/data reutilizam o mesmo artefato e não acrescentam linhas. Conteúdo alterado cria nova revisão. Arquivo inválido é preservado em RAW com motivo de rejeição e zero linhas Bronze. Publicação de RAW e linhas Bronze ocorre na mesma transação local. Não há scheduler, CDC, geração financeira ou promessa de concorrência distribuída.

Permissões locais: acesso do processo ao arquivo SQLite, sem autenticação própria, grants ou RLS. DDL Databricks usará o catálogo atual e schema dedicado; privilégio mínimo, identidade de serviço e segregação de visitantes continuam sem prova. Não expor estas tabelas ao Friedman ou apresentá-las como carteira real.

## Plano curto e arquivos

1. Escrever testes de criação/carga, repetição, revisão, rejeição, retenção dos bytes, preservação de banco incompatível e CLI fora da raiz; observar falha antes do carregador.
2. Criar scripts/customer_fixture.py, sql/local/001_customer_fixture.sql e fixtures/customer_reference/*.csv. Usar transações e parâmetros SQL; nunca apagar tabelas ou o ambiente para obter sucesso.
3. Criar sql/databricks/001_customer_fixture.sql somente como DDL preparado, sem conexão com a conta. Não anunciar execução remota.
4. Executar suíte completa e demonstração em artifacts/customer_fixture.sqlite3, ignorada pelo Git; registrar contagens e verificações. Atualizar README, desenvolvimento, arquitetura e condições de autonomia em AGENTS.md.
5. Commit, envio e PR pequenos, com CI observado antes do merge, cobertos pela autorização de 10/12. Sem reescrita de histórico, upgrade ou instalação.

## Aceitação

- AC-01: banco local real com duas tabelas e a view; v1 tem um artefato e três registros publicados.
- AC-02: repetição idempotente; v2 mantém histórico (dois artefatos, seis registros Bronze) e view com três clientes e UF corrigida.
- AC-03: entrada inválida fica rejeitada em RAW, sem nova publicação Bronze; view anterior preservada.
- AC-04: bytes e hash conferem; FKs locais ativas; banco de outra aplicação é recusado sem alteração de conteúdo.
- AC-05: CLI funciona fora da raiz, com espaços em caminhos; nenhum pacote, rede, credencial ou serviço remoto necessário.
- AC-06: suíte completa e CI aprovados com skips/simulações identificados; limites SQLite/Databricks explícitos.

Fontes técnicas consultadas em 10/12/2026: [sqlite3 do Python 3.12](https://docs.python.org/3.12/library/sqlite3.html), [CREATE TABLE Databricks](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using) e [limites Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). SQLite não precisa de servidor separado; o DDL remoto continua sujeito a prova na conta.

## Evidências e limites

TDD: antes do carregador, sete testes falharam explicitamente por Customer fixture loader is missing. Na primeira execução com implementação, seis passaram e a limpeza do teste de banco incompatível encontrou WinError 32: o context manager de sqlite3 finaliza a transação, mas não fecha a conexão. A fixture de teste foi corrigida para fechar a conexão explicitamente, sem alterar suas asserções. Foi acrescentado um oitavo caso de rollback por falha SQL real induzida por trigger. Os oito casos passaram.

Comandos executados com `.\.venv\Scripts\python.exe -B` no Windows e CPython 3.12.10:

| Comando/ensaio | Resultado |
|---|---|
| -m unittest discover -s tests -p test_customer_fixture.py -v | Oito testes aprovados, retorno zero |
| scripts/customer_fixture.py | Revisão 1 publicada: um artefato, três linhas Bronze e três atuais |
| Mesmo comando repetido | Mesmo artifact_id, reused true, contagens inalteradas |
| --input fixtures/customer_reference/2026-01-31_v2.csv | Revisão 2: dois artefatos, seis linhas Bronze e três atuais; DEMO-003 com RJ |
| --input fixtures/customer_reference/2026-01-31_invalid.csv | Retorno 1 esperado, revisão 3 rejected; três artefatos, seis linhas Bronze e três atuais preservados |
| scripts/verify.py, versão final do código | 27 testes descobertos/executados: 26 aprovados e um skipped por WinError 1314; retorno zero |
| Inspeção SQLite do banco gerado | Duas tabelas e uma view; integrity_check ok, foreign_key_check vazio; bytes RAW e hashes conferem com os três CSV |
| Preservação do ambiente | 861 arquivos da .venv mantêm hash agregado 81631d1687585d8b331c6e3799d3987c2d18fe81a93463270110240dccef04ef |
| Conferência documental/escopo | 15 Markdown, 84 links locais, sintaxe dos dois novos Python e LF conferidos; 15 arquivos no escopo, índice vazio; git diff --check zero |

Os ensaios do novo carregador usam bancos reais e diretórios temporários; o caso de trigger é injeção controlada de falha SQL. As simulações do bootstrap e o symlink local ignorado continuam identificados; não são provas do Databricks. A prova do novo lote é local. O CI da base das skills passou no run 48559963438, evento push, head 7a80fd9; não é apresentado como CI desta implementação nova.

| Arquivo | SHA-256 da versão local verificada |
|---|---|
| scripts/customer_fixture.py | 9d70d32c88500b7ae63b9b174e90c19fd0e463c61ccdcf89745ccad3d1f4d368 |
| tests/test_customer_fixture.py | 0258d5266f708ab36629b360b579652f77865ca34429b7a78816ba32f794b2a9 |
| sql/local/001_customer_fixture.sql | 520dc1367f3691cd10435ee27338ec7acb6c6f129dbef50238ba95e2303172fa |
| sql/databricks/001_customer_fixture.sql | 4a345dbc4ecd32b04d9b9f211eef663963e09af8e9a010e081075bf30f323468 |

Autoavaliação do executor: interface, SQL parametrizado, replay de revisão antiga, rejeição sem substituir publicação, rollback e preservação conferidos; nenhum achado funcional conhecido pendente no escopo local. Não houve revisão técnica independente. O DDL remoto foi lido contra a documentação, sem parser Spark ou execução na conta. A saída artifacts/customer_fixture.sqlite3 está ignorada pelo Git e disponível para consulta local.

Handoff: sob a autorização de avanço autônomo de 10/12/2026, registrar um commit feat: add reproducible customer fixture tables, enviar a branch, abrir PR e integrar somente após CI aprovado. Preservar a branch e o histórico; registrar o SHA pelo Git. Próximo passo técnico após o lote local: validar e executar o DDL na conta Databricks mediante autorização específica de uso do OAuth existente e criação do schema/tabelas. Regras de crédito, contratos e indicadores permanecem dependentes de autoria de negócio; não foram inferidos deste fixture.

Atualização de continuidade em 10/12/2026: DATA-001 integrada no [PR #4](https://github.com/Henri-fernandes/banking-data-platform/pull/4), merge 81224c080b41c1a9fb05e243d44dae7af391e21c. CI do PR, run 48561901431, e da main, run 48562144838: 27 testes aprovados, zero skips. Após autorização específica do OAuth e dos objetos, a [DATA-002](0006-databricks-customer-fixture.md) criou/carregou as duas tabelas Delta e a view na conta Free, com reconciliação e replay reais. O hash do DDL acima identifica a versão preparada na DATA-001; o marcador e a execução da versão seguinte estão documentados na DATA-002.
