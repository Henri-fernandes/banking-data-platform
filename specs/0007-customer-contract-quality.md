# DATA-003: contrato executável e qualidade do cadastro

Data: 10/12/2026. Base: a636f5fe0df22f8b51d85e63edb1fa1b5d8d0d7a, DATA-002 integrada no PR #5; CI push 48616877173 aprovou 41 testes, zero skips.

## Demanda e autorização

O responsável pediu avanço na proposta de centralizar colunas/tipos/chaves/regras existentes, compartilhar a validação entre os carregadores e gerar relatório por carga. O avanço autônomo das primeiras versões e o fluxo Git permanecem autorizados. Esta é uma alteração delimitada do fluxo cadastral existente, sem nova fonte, volume, regra financeira, dependência ou infraestrutura. Não será usado OAuth nesta entrega: a implementação remota será conferida por testes locais, sem atribuir a eles uma nova execução na conta.

## Proposta e decisões

- metadata/customer_reference.v1.json é o contrato do CSV e de seus três campos em Bronze: identidade, autoria derivada da DATA-001, origem sintética, licença não atribuída, grão, tipos string, nulabilidade, chave customer_id, expressões de formato, PF/PJ, atualização manual e política de rejeição integral do artefato. Não é um contrato financeiro. Tipos e relacionamentos técnicos RAW/linhagem continuam no DDL da DATA-001/002.
- scripts/customer_contract.py carrega o contrato versionado com biblioteca padrão, valida os recursos suportados e fornece a validação compartilhada. Preservar mensagens de erro, identificação por fonte/data/hash, bytes, revisões e resultados anteriores. Não criar framework de contratos, gerador de SQL, plugin ou nova camada.
- O carregador local usa as regras do contrato, confere os três campos do DDL contra ele e acrescenta quality ao resumo. Após uma carga concluída ou rejeitada, grava atomicamente o último relatório ao lado do banco, substituindo a extensão por .quality.json. Em replay, publicados são os registros associados ao artefato, não linhas novas inseridas. Falha SQL não gera um novo relatório; falha ao gravar o relatório não reverte dados já commitados, e a CLI retorna erro.
- O carregador remoto usa a mesma validação no snapshot e deriva do contrato a assinatura dos três campos Bronze. Após reconciliação/publicação e replay bem-sucedidos, inclui qualidade de cada artefato e totais no relatório já existente. Não alterar DDL remoto, parâmetros de autenticação ou protocolo de publicação.
- received_rows é a quantidade de registros CSV após o cabeçalho quando a leitura estrutural é possível. Para erro de decodificação/CSV, é null, sem fingir uma contagem. published_rows corresponde a Bronze daquele artefato; rejected_rows inclui todos os recebidos de um arquivo rejeitado, inclusive registros individualmente corretos. O relatório mostra primeiro motivo, versão e SHA-256 do contrato, sem valores cadastrais ou conteúdo de entrada.

Alternativas: manter regras embutidas preservaria a duplicação; biblioteca externa/JSON Schema acrescentaria instalação e operação desnecessárias para três campos. A opção escolhida é JSON restrito e funções específicas deste fixture. Mudança semântica futura exige nova versão e decisão de migração; este trabalho só transcreve o comportamento aprovado.

## Plano e critérios

1. Testes antes do módulo: regras declarativas efetivamente consumidas, formato/encoding/chave, contrato inválido, contagens de rejeição integral e fingerprint; testes de integração para replay, relatório local atômico, falha de escrita após commit e relatório remoto com transporte simulado.
2. Implementar o contrato e compartilhar validação, mantendo os testes anteriores e os três IDs de artefato da DATA-002. Conferir os campos Bronze contra o contrato nos dois carregadores.
3. Executar scripts/verify.py com Python do projeto; exercitar v1, v2, rejeição e replay em banco temporário, além da conferência somente leitura do snapshot existente. Não autenticar na conta nem reprocessar dados remotos.
4. Atualizar README, arquitetura/desenvolvimento, AGENTS e handoff; publicar a entrega pequena e integrar após CI aprovado no head atual. Sem revisão independente pelo próprio executor.

Aceite: AC-01 regras únicas e consumidas pelos dois fluxos; AC-02 comportamento e IDs anteriores preservados; AC-03 relatórios corretos para sucesso/rejeição/replay e contagem desconhecida; AC-04 relatório local anterior preservado em falha de substituição, sem alegar rollback do banco; AC-05 testes/CI sem serviços e sem instalações; AC-06 limites da evidência remota e próximos passos registrados.

Arquivos previstos: metadata/customer_reference.v1.json; scripts/customer_contract.py; scripts/customer_fixture.py; scripts/databricks_customer_fixture.py; testes de contrato e carregadores; .gitattributes para LF do JSON; README, AGENTS, docs/architecture.md, docs/development.md e especificações DATA-002/003. DDL e fixtures existentes não precisam mudar.

## Evidências e limites

Implementação verificada em 10/12/2026, Windows/CPython 3.12.10, com `.\.venv\Scripts\python.exe -B`:

| Comando/ensaio | Resultado |
|---|---|
| -m unittest discover -s tests -p test_customer_contract.py | Nove casos aprovados: regras consumidas, identidade/hash, encoding/CSV, rejeição integral, versão/recursos inválidos, incoerência de publicação e gravação atômica |
| scripts/verify.py, código final | 54 testes descobertos/executados: 53 aprovados, um skipped por WinError 1314 no symlink real; retorno zero |
| Comparação efêmera com parse_customers da base a636f5f | 135 cenários sintéticos, mesmos registros ou mesma primeira mensagem de erro: válidos, formatos, enumerações, duplicatas, cabeçalho, BOM e CSV inválido |
| CLI em banco temporário: v1, v2, invalid, replay v2 | Retornos 0, 0, 1 esperado, 0; relatórios iguais ao JSON da CLI; último replay reused=true e três publicados, sem duplicação |
| Snapshot existente, somente leitura | Três IDs anteriores preservados; oito recebidos históricos, seis publicados e dois rejeitados; banco SQLite e relatório Databricks da DATA-002 mantiveram SHA-256 idêntico antes/depois |
| Falhas de relatório | Substituição simulada preserva arquivo anterior e limpa temporário; erro posterior ao commit não desfaz dados, replay recupera relatório; SQL simulado falho impede relatório novo; rollback SQL real continua no teste anterior por trigger |
| Fluxo remoto | Client/publicação simulados verificam inclusão de quality após sucesso e ausência de relatório em falha; erro de gravação retorna 1 após publicação. Nenhum OAuth, API remota ou compute foi usado |
| Preservação | DDL, fixtures, bootstrap, verificador, configuração Python e workflow sem alteração; .venv mantém 861 arquivos e agregado SHA-256 lexical de17f78ed3c733f1bd8ce361588d6fec3d613bd49ee3850532b222a446bcb9f9, mesmo da DATA-002 sob esse método |
| Conferência documental | 17 Markdown, 95 links locais, UTF-8, LF de Python/JSON e sintaxe Python aprovados; git diff --check zero; saídas em artifacts/ ignoradas |

TDD: testes iniciais falharam pela ausência do módulo. Casos adicionais demonstraram a pasta de relatório ausente e a chave física ainda não conferida; ambos foram corrigidos. A fixture de teste passou a fechar a conexão também quando uma recusa esperada ainda não acontecia. Depois dos ajustes, a suíte completa passou. O contrato transcreve as regras anteriores; os testes que alteram uma cópia em memória apenas demonstram consumo das declarações, sem publicar novas regras.

A evidência local artifacts/customer_fixture_contract_check.json identifica escopo offline, hash do contrato, quatro execuções reais da CLI temporária, totais e hashes dos arquivos preservados. Não substitui prova de nova execução no Databricks. O relatório remoto anterior não foi reescrito com resultados simulados.

| Arquivo | SHA-256 verificado |
|---|---|
| metadata/customer_reference.v1.json | 03aaa7fdbbc98187feed917e4f2892f6aab48bf09ddd201d460f30e34f711975 |
| scripts/customer_contract.py | db78d3f54a637b15297560964702b85ac955b90cbb6f2ece4905f822452ffb95 |
| scripts/customer_fixture.py | 8ef0ed8fb98a7b766374952a15890e27905d2ef4551b168323717c1bfd2ddf06 |
| scripts/databricks_customer_fixture.py | 015cae74016cbfb44b2ed8c467b7ba69d2a43505abd0a008563e1088cfc8f962 |
| tests/test_customer_contract.py | 81d54e6f73c8d3902ee055d37ca74ba5501cb56f41386fff15aed83c3bbb66fa |
| tests/test_customer_fixture.py | 3bc958c3d6bde0351bb58723813c395e5ede061aab1485a5ab574f6ceb1d1be0 |
| tests/test_databricks_customer_fixture.py | 5c9744157c4f48af603dfba8a3576845b31969bee5372f835e1bbd00028e3c63 |

AC-01 a AC-06 atendidos no alcance descrito. Autoavaliação do executor, sem revisão técnica independente. A camada remota foi adaptada/testada localmente; uma nova execução real com esta versão continua pendente e exige respeitar o alcance de OAuth/objetos da DATA-002. Nenhuma fonte pública, regra financeira ou tabela adicional foi implementada.

Publicação rastreada pelo [PR #6](https://github.com/Henri-fernandes/banking-data-platform/pull/6), branch feat/customer-contract-quality. A implementação está no commit 192992de313ab2b3703dcc75d3394954c6d0b5d3; esta atualização documental preserva os hashes acima. O PR reúne os checks de seu head atual, a referência ao merge e a evidência do CI integrado, distinguindo esses resultados da execução local e da prova Databricks anterior.

Estado: implementada e verificada localmente, com publicação no PR #6. Handoff: integração condicionada a CI aprovado no head atual, preservando branch e histórico. Próximo passo de produto: apresentar proposta de expansão da base com tabelas relacionadas, fontes, período e volume antes de implementar; requisitos financeiros precisam de autoria/versionamento e novos acessos não decorrem desta entrega.

Continuidade: PR #6 integrado em eeeff7365ab098631a9fdc63b3c24c566f415e6b; CI push 48623975017 aprovou 54 testes, zero skips. A [DATA-004](0008-related-customer-base.md) apresenta a proposta de expansão; pesquisa pública não implica ingestão, criação remota ou aprovação do recorte financeiro.
