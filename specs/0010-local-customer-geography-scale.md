# DATA-006: lote B local de 300 clientes e três referências

Data: 10/12/2026. Base: e479d4e1d0d47400006c9efff1f3cde9388a799a, DATA-005 integrada no PR #8; CI push 48640777666 aprovou 69 testes, zero skips.

## Autorização e escopo

Após a entrega A, foi apresentado o próximo passo de 300 clientes em três referências, totalizando 900 registros históricos; o responsável respondeu “avance”. Esta entrega implementa o lote B local da DATA-004, em artifacts/customer_geography_scale_pilot.sqlite3. Mantém o lote A, o fixture, o snapshot público existente e o Friedman. Fluxo Git autônomo vigente. Não usa rede/OAuth, instala dependências, cria recursos remotos, gera valores financeiros ou amplia o volume além do recorte apresentado.

## Decisões e plano curto

1. metadata/customer_geography_scale.v1.json versiona o algoritmo e parâmetros: 300 IDs DEMO-001 a DEMO-300, sementes exatas do CSV v2, referências 31/01, 28/02 e 31/03/2026. Preservar os três registros iniciais; IDs 004 a 300 alternam PF para ímpar/PJ para par e percorrem UFs ordenadas por state_id em ciclo. São escolhas de teste já propostas, sem distribuição estatística/comercial. Atributos iguais nas três datas testam referências lógicas, sem simular eventos ou mudança de perfil.
2. scripts/customer_geography_scale.py gera CSV determinístico em memória, com UTF-8/LF, e reutiliza as funções de ingestão/reconciliação/publicação da DATA-005. Não alterar DDL ou o carregador anterior. O cache UF é obrigatório e validado; ausência/incompatibilidade interrompe antes de criar o banco. Captura pública continua sendo ação separada do lote A.
3. Guardar proveniência do gerador (versão, hash de configuração/código e semente) no relatório do lote. RAW preserva os CSV gerados. A identidade de artefato/release continua dependendo dos bytes, referência e contratos de leitura/relacionamento existentes; a configuração do produtor não altera a semântica desses contratos nem exige DDL novo.
4. Antes de escrever, recusar arquivos colidindo, relatório de outra aplicação e banco com artefatos/releases fora do conjunto esperado. Isso também recusa uso acidental do lote A como destino. Não apagar/reinicializar dados para recuperar o estado.
5. Ingerir UF uma vez e publicar sequencialmente as três referências. Cada artefato e cada release mantém sua própria transação: não prometer atomicidade do lote inteiro. Em falha intermediária, referências anteriores permanecem publicadas; o relatório de lote só é substituído quando as três terminam e a reconciliação global passa. Reexecutar retoma entradas existentes e conclui as restantes.
6. Conferir exatamente quatro artefatos RAW, 27 UFs, 900 registros Bronze, três releases, 900 linhas Silver, 300 clientes distintos e 300 por referência; IDs/UF/contratos e bytes devem corresponder aos gerados. O relatório resume volumes e releases, sem listar os 900 registros na saída padrão. Não gerar CSV externo desnecessário: seus bytes estão em RAW e podem ser reproduzidos pelo gerador.
7. Testes antes do código: estabilidade de bytes/sementes, ordenação UF, três identidades por referência, replay integral, falha SQL real em fevereiro com recuperação, recusa de banco A/snapshot diferente/caminhos indevidos, ausência de cache sem consulta à rede e CLI offline fora da raiz.
8. Executar scripts/verify.py e o lote B com o snapshot real já capturado; repetir com rede bloqueada e conferir integridade, relações/contagens e hashes do lote A/fixture/cache antes e depois. Atualizar documentação e publicar/integrar após CI no head atual, sem confundir testes sintéticos com execução no Databricks.

Aceite: AC-01 300 clientes e 900 linhas nas três referências aprovadas; AC-02 reprodução de bytes/IDs e sementes; AC-03 replay sem duplicação; AC-04 retomada após falha de uma referência sem apagar publicações anteriores; AC-05 arquivos/implementação anteriores preservados e nenhuma rede/dependência; AC-06 evidências locais/CI com limites, proveniência e próxima etapa.

Arquivos: gerador/metadata e teste novos; AGENTS, README, docs/architecture.md, docs/development.md, continuidade DATA-005 e esta especificação. Script/contratos/SQL do lote A e CI permanecem inalterados.

## Evidências e limites

Verificação em 10/12/2026, Windows/CPython 3.12.10, com `.\.venv\Scripts\python.exe -B`:

| Comando/ensaio | Resultado |
|---|---|
| -m unittest discover -s tests -p test_customer_geography_scale.py | Sete casos aprovados: geração/sementes/distribuição, referências/IDs, replay, recuperação SQL, isolamento do lote A, snapshot/caminhos e CLI offline |
| scripts/verify.py, versão final | 76 descobertos/executados: 75 aprovados e um skipped por WinError 1314 no symlink real; retorno zero |
| scripts/customer_geography_scale.py, captura real existente e urlopen bloqueado | Retorno zero; quatro artefatos RAW, 27 UFs, 900 cadastros Bronze/Silver, três releases e 300 clientes distintos; nenhuma rede |
| Consulta SQLite por referência | 31/01, 28/02 e 31/03/2026: 300 linhas e 300 clientes distintos em cada referência; 27 UFs representadas no conjunto |
| Repetição real com rede bloqueada | Retorno zero; os três release_id iguais e reused=true em todos, sem duplicar linhas ou artefatos |
| Integridade local | integrity_check=ok e foreign_key_check vazio; cada artefato cadastral tem o mesmo hash de CSV e ID distinto por referência |
| Interrupção SQL em teste | Trigger real abortou o release de fevereiro; janeiro manteve 300 linhas. Após remover o trigger, a reexecução reutilizou janeiro e completou fevereiro/março, totalizando 900 |
| Preservação | Hashes do banco/relatório A, cache UF, fixture e relatório Databricks idênticos antes/depois; scripts/contratos/DDL anteriores, fixtures e CI inalterados |
| Ambiente/documentação | 861 arquivos da .venv, agregado lexical de17f78ed3c733f1bd8ce361588d6fec3d613bd49ee3850532b222a446bcb9f9 inalterado; 20 Markdown, 109 links locais, UTF-8/LF/sintaxe e git diff --check aprovados |

TDD: os testes iniciais falharam por módulo ausente; os sete casos passaram após a implementação e a suíte completa confirmou a regressão. Testes usam catálogo UF sintético, SQLite, trigger e subprocesso reais; bloqueio de urlopen detecta eventual consulta indevida. A demonstração usa o snapshot público real já capturado na DATA-005, sem consultar novamente a API. Não representa execução no Databricks ou prova de escala distribuída. Autoavaliação do executor, sem revisão independente.

O CSV gerado tem SHA-256 d0558389864d829691ff55cdaf2640a2580ae9f04a156644bf4337763cdfb2e8. Os atributos são idênticos nas três referências; isso demonstra partições/referências lógicas, não eventos ou evolução comercial. O relatório inclui a versão/hash do produtor e a semente; RAW conserva os bytes. O manifesto de contratos da publicação segue o da DATA-005, pois interpretação e relacionamento não mudaram.

Releases da demonstração:

| Referência | release_id |
|---|---|
| 2026-01-31 | 05801b5f91aa56e63e1f444cbd78223d3742b2f99a920e20761eae59656e66c6 |
| 2026-02-28 | b07258c2941c1b45e36d147d0e98277fa8f8ad5a0ed76e6ede413d22e5265e30 |
| 2026-03-31 | 1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8 |

artifacts/customer_geography_scale_evidence.json registra os dois resultados, volumes por referência e hashes dos arquivos preservados; o relatório .quality.json resume a última execução concluída. Banco, relatório e evidência estão ignorados pelo Git. Nenhuma instalação, OAuth ou alteração do Friedman foi necessária.

| Arquivo | SHA-256 verificado |
|---|---|
| metadata/customer_geography_scale.v1.json | 5766e422cc0880c47b0a1c1a1754a54646f28a7cc532a760517819a859753781 |
| scripts/customer_geography_scale.py | 0325ba1b9822c37db6eb9e5f553370f58d625786c0affb168731925b0f66c4ee |
| tests/test_customer_geography_scale.py | 45655611ddbabd91b60ddf156c2b6f7c785886c87e94eeb34fc3fdccba557cd9 |

AC-01 a AC-06 atendidos no alcance descrito.

Publicação rastreada pelo [PR #9](https://github.com/Henri-fernandes/banking-data-platform/pull/9), branch feat/local-customer-geography-scale. A implementação está no commit 4e7164957d1fe2f31022611bfd3a75b0128379c3; esta atualização documental preserva os hashes acima. O PR reúne os checks do head final e a referência ao merge. A demonstração com snapshot real permanece evidência local separada dos testes de CI.

Estado: implementado e executado localmente, publicado no PR #9. Handoff: integração condicionada a CI aprovado no head atual, preservando branch e histórico. Próximo avanço técnico: preparar a portabilidade do lote A para Databricks com DDL/carregador verificáveis offline; execução com OAuth e novos objetos exige autorização específica. Não enviar automaticamente o lote B nem definir regras bancárias por inferência.

Continuidade: PR #9 integrado em 4d141f7ded7b8e3f84e8dc150b6b7e16ecd300c9; CI push 48686446963 aprovou 76 testes, zero skips. A [DATA-007](0011-databricks-geography-preparation.md) prepara o lote A para Databricks, sem usar credenciais ou criar os novos objetos nesta etapa.
