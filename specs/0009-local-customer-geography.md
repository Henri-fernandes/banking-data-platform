# DATA-005: lote A local de clientes e UFs

Data: 10/12/2026. Base: d65779a76f65ca9b393331cfb969e0ddae051461, proposta DATA-004 integrada no PR #7, CI push 48634650138 aprovado com 54 testes.

## Autorização e resultado

Após a apresentação da proposta (três clientes + UFs, quatro tabelas e uma view), o responsável pediu “avance”. Isso autoriza o lote A local descrito na DATA-004, com captura pública limitada, sem ampliar para 300 clientes, criar objetos remotos, usar OAuth, instalar dependências ou definir regras financeiras. Fluxo Git autônomo das primeiras versões mantido.

Implementar artifacts/customer_geography_pilot.sqlite3, separado do fixture existente, com raw_artifact, bronze_state_reference, bronze_customer_reference, dataset_release e silver_customer_geography. Cliente padrão: CSV v2 de 31/01/2026. UFs: snapshot IBGE com referência na data UTC da captura, sem alegar vigência territorial em janeiro.

## Decisões e plano curto

1. Metadados restritos em metadata/ibge_states.v1.json e metadata/customer_geography.v1.json. Reutilizar customer_contract.py, sem alterar a regra cadastral v1. O conjunto de contratos e seus hashes participa da identidade do release.
2. Captura em scripts/customer_geography.py: URL pública fixa, timeout de vinte segundos e limite de 256 KiB, inclusive após eventual Content-Encoding gzip. Preservar bytes JSON após decodificar apenas o transporte HTTP, sem reserializar/normalizar; guardar URL, encoding, captura e hash em manifesto local ignorado. Na primeira execução, capturar; depois, reutilizar o manifesto para replay offline. --refresh-states solicita captura nova; só substituir o cache após validar a UF. Falha HTTP não é dado vazio.
3. SQLite novo, identificado por application_id e versão, com conferência do schema contra DDL próprio; recusar banco de outra aplicação sem apagá-lo. Conexões FK ON e operações de escrita com BEGIN IMMEDIATE. RAW/Bronze são commitados por artefato para diagnóstico; dataset_release só é inserido depois da reconciliação integral dos bytes/linhas e do relacionamento. Erro SQL no release reverte essa publicação, preservando os artefatos já commitados.
4. IDs de artefato mantêm fonte/referência/hash. release_id usa fonte cadastral, referência, IDs de cliente/UF e hash do conjunto de contratos em JSON canônico. Replay de par antigo reutiliza sua publicação sem avançar revisão; novo par com revisão cadastral obsoleta é recusado. A view guarda todos os releases, e a CLI distingue linhas históricas das linhas da revisão atual por referência.
5. Relatório ao lado do banco com extensão .quality.json: status dos artefatos, quality cadastral Bronze existente, contagens Silver separadas, motivo de recusa e publicação atual. Escrever atomicamente após resultado concluído/rejeitado. Erro de captura/SQL não substitui o relatório anterior; erro ao salvar o relatório não reverte dados já commitados.
6. Testes antes do código: validação de JSON/27 UFs/cinco regiões, duplicatas/tipos/inconsistência regional; relação/replay/correção; UF ZZ só recusa Silver; bytes/hashes/órfãos; falha SQL real por trigger; HTTP/cache/gzip/limites simulados e CLI offline real fora da raiz. Catálogo de teste gerado sinteticamente, sem versionar cópia da resposta IBGE.
7. Executar scripts/verify.py e o lote A com uma captura pública real; repetir com cache sem rede e confirmar IDs/contagens. Conferir SQLite e preservar os hashes do fixture/relatório remoto existentes. Publicar somente código, SQL, metadados, testes e documentação, após CI do head atual.

Critérios: AC-01 quatro tabelas + view e três linhas relacionadas reais locais; AC-02 27 UFs válidas no snapshot e preservação de bytes/URL/captura; AC-03 replay/correção sem substituir histórico; AC-04 referência inválida/UF ausente/falha HTTP/SQL não publica saída incorreta; AC-05 integridade de banco e relatórios com estágio explícito; AC-06 sem OAuth/instalação/dados externos no Git; AC-07 evidência real e simulada distintas.

Arquivos: dois metadados novos, sql/local/002_customer_geography.sql, scripts/customer_geography.py, tests/test_customer_geography.py; AGENTS, README, docs/architecture.md, docs/development.md e continuidade DATA-004/005. Contratos, DDL, scripts e fixtures anteriores preservados.

## Evidências e limites

Verificação em 10/12/2026, Windows/CPython 3.12.10, usando `.\.venv\Scripts\python.exe -B`:

| Comando/ensaio | Resultado e alcance |
|---|---|
| -m unittest discover -s tests -p test_customer_geography.py | Quinze casos aprovados na versão final; catálogo de teste sintético, sem copiar o JSON público para fixtures versionados |
| scripts/verify.py, versão final | 69 testes descobertos/executados: 68 aprovados e um skipped por WinError 1314 no symlink real; retorno zero |
| scripts/customer_geography.py, captura pública real | Retorno zero; [IBGE UFs](https://servicodados.ibge.gov.br/api/v1/localidades/estados?orderBy=id), 2.446 bytes, 27 UFs e cinco regiões; JSON SHA-256 7ca1368dea3af83cba1af84ae8a7e88f1173c97586831d086cc8b3c1ba9c6596 |
| SQLite gerado, consulta somente leitura | raw_artifact=2, bronze_state_reference=27, bronze_customer_reference=3, dataset_release=1 e silver_customer_geography=3; integrity_check=ok e foreign_key_check vazio |
| Replay real com urlopen bloqueado | Retorno zero, mesmo release_id, reused=true, três linhas atuais/históricas e nenhuma duplicação; não chamou rede |
| Versão final, snapshot real em banco temporário novo e replay principal | Inserção nova e replay aprovados com rede bloqueada; mesmos artefatos/release e três clientes, incluindo conferência de metadados após gravação |
| Relacionamentos reais | DEMO-001 → SP → São Paulo; DEMO-002 e DEMO-003 → RJ → Rio de Janeiro. Referência cadastral 31/01/2026; referência UF na data UTC da captura |
| Regressão e preservação | ID cadastral b53131d31fe18eafca00eb491fed1e211b7fcef0e1ed0913539549a1ff10dc95 preservado; banco do fixture e relatório Databricks mantiveram hashes antes/depois; scripts/contratos/DDL/fixtures anteriores e CI sem alteração |
| Ambiente e documentação | .venv com 861 arquivos e agregado lexical de17f78ed3c733f1bd8ce361588d6fec3d613bd49ee3850532b222a446bcb9f9 inalterado; 19 Markdown, 103 links locais, UTF-8/LF, sintaxe Python/JSON e git diff --check aprovados |

Release real: 0192e594b24eaaafcf2a60c82c626f4a338a5340e2d1ca2539a4acbb036545d9. O arquivo v2 foi o primeiro cadastro no banco novo, por isso a revisão local começa em 1; o fixture antigo permanece com seu histórico próprio. O relatório .quality.json distingue publicação Bronze da Silver e mostra os IDs fixados, estágio atual e clientes. artifacts/customer_geography_evidence.json registra a captura real, contagens, replay offline, verificação final e hashes dos arquivos preservados. Saídas de dados estão ignoradas pelo Git.

TDD: a primeira execução dos testes falhou pela ausência do módulo. Os onze casos iniciais passaram com a implementação. Casos adicionais revelaram a necessidade de conferir os IDs/metadados do release e toda a saída Silver, não só a contagem, além de recusar colisão de caminhos e cache/relatório de outra aplicação antes de escrever. Um trigger de teste alterando o manifesto após INSERT reproduziu uma lacuna na primeira conferência; a reconciliação passou a reler também o release gravado. Após os ajustes, quinze casos e a suíte completa passaram; a versão final foi novamente exercitada com o snapshot real.

SQLite/FKs, subprocesso offline, rollback e triggers são reais em bancos temporários. HTTP/gzip, indisponibilidade e respostas inválidas são simulados na suíte; a consulta IBGE real ocorreu na demonstração separada. Alterações de referência/cadastro inválido deixam a publicação válida anterior; correções preservam histórico e um novo par com cadastro obsoleto é recusado. Verificações de integridade não tornam o arquivo local um serviço protegido contra seu proprietário.

O manifesto preserva os bytes JSON após decodificar transporte, sem reserializar; a fonte, encoding e captura são registrados. O timeout configurado é de socket, sem promessa de prazo total contra envio contínuo lento. A licença específica da API segue sem identificação nas fontes consultadas, registrada como tal; a resposta externa não foi redistribuída no Git. Nenhuma instalação, OAuth, warehouse ou alteração no Friedman foi necessária.

| Arquivo | SHA-256 verificado |
|---|---|
| metadata/ibge_states.v1.json | c707f004c089056820053333cf2f79740bfac1481678010354975dbfc579722f |
| metadata/customer_geography.v1.json | 8f9351e0dfb32edecbfa16cacb933bf706f25d3ef48ac6078831bf6b041d0731 |
| sql/local/002_customer_geography.sql | 8890042b05a11d0ca0ae51bd300d6f85f846beea77946c1f08a1f00d0bf78083 |
| scripts/customer_geography.py | bad5b6cf66686983917636bbfe4d7b011911190d2379d0702fac13a074326cfa |
| tests/test_customer_geography.py | 1c530010b30db4c5165105de90c9495fef311e27f21fb14041a29e9030b682f0 |

AC-01 a AC-07 atendidos no alcance descrito. Autoavaliação pelo executor; sem revisão técnica independente.

Publicação rastreada pelo [PR #8](https://github.com/Henri-fernandes/banking-data-platform/pull/8), branch feat/local-customer-geography-pilot. A implementação está no commit cf30b0e1ed58f0118b87b4d8f54eeb58808fc119; esta atualização documental preserva os hashes acima. O PR reúne os checks do head final e a referência ao merge. CI confere os testes locais/simulados; não é atribuído a ele o download IBGE real da demonstração.

Estado: implementada e executada localmente, com publicação no PR #8. Handoff: integração condicionada a CI aprovado no head atual, preservando branch e histórico. Próximo avanço: delimitar o lote B local de 300 clientes x três referências em outro arquivo, conforme DATA-004; migração remota exige autorização própria para OAuth/novos objetos e não decorre desta entrega.

Continuidade: PR #8 integrado em e479d4e1d0d47400006c9efff1f3cde9388a799a; CI push 48640777666 aprovou 69 testes, zero skips. Após o pedido de avanço do responsável, a [DATA-006](0010-local-customer-geography-scale.md) implementa o lote B em outro arquivo, com o mesmo snapshot e processamento, preservando este lote A.
