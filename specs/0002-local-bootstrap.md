# FND-002: bootstrap local

Autoria: elaboração assistida por Codex a partir das diretrizes do responsável. Data: 03/12/2026; revalidação, publicação e integração em 09/12/2026. Autoridade de aprovação: responsável pelo projeto. Estado: bootstrap implementado e verificado no Windows, integrado à main pelo PR #1.

## Problema, objetivo e autorização

A .venv existente funciona, mas sua criação e conferência ainda dependem de comandos e escolhas manuais. O launcher do computador oferece várias versões de Python. Precisamos evitar usar outro interpretador sem perceber, compartilhar ambiente entre projetos ou substituir uma .venv incompatível.

O objetivo proposto é oferecer um bootstrap pequeno que confira o ambiente existente e crie uma .venv ausente com a mesma versão de Python, usando somente a biblioteca padrão. A reprodução pretendida cobre versão do interpretador, localização e isolamento de pacotes globais; não promete ambientes binariamente idênticos entre máquinas.

O responsável autorizou o planejamento e a atualização do handoff, aprovou esta especificação e depois confirmou seguir o [plano de execução](../docs/superpowers/plans/2026-12-03-local-bootstrap.md), sequencialmente nesta sessão. Em 09/12/2026, autorizou o commit com o título feat: add reproducible local Python bootstrap e os dez arquivos apresentados, após revalidação. Depois concedeu autorizações separadas para envio, abertura do PR #1 e merge, executados conforme o handoff. Essas autorizações não abrangem instalação de pacotes ou infraestrutura de outra entrega. As condições permanentes estão em [AGENTS.md](../AGENTS.md#condições-operacionais).

## Fatos e decisões

| Classificação | Registro |
|---|---|
| Fato revalidado em 03/12 | .venv executa CPython 3.12.10 e contém apenas pip 25.0.1 |
| Fato revalidado em 03/12 | A instância de Python informa sys.prefix diferente de sys.base_prefix |
| Fato local | Commit-base 6bb943f existe; antes desta edição main estava limpa e alinhada à referência local origin/main |
| Evidência anterior | Commit e envio da FND-01 confirmados no [handoff](0001-foundation.md#handoff) |
| Decisão implementada | Fixar inicialmente CPython final 3.12.10, já disponível, sem baixar outro interpretador |
| Decisão implementada | Guardar a exigência de versão no campo padrão project.requires-python do pyproject.toml |
| Decisão implementada | Criar ambiente novo sem pip ou outros pacotes; preservar um ambiente válido existente |
| Verificado | Bootstrap executado no ambiente do autor; criação real e reutilização verificadas em diretório temporário |

A fixação inicial representa o ambiente disponível, não uma afirmação de que seja a versão mais recente. Alterar a versão exigirá mudança explícita da configuração e nova validação. Nenhuma fonte ou regra financeira faz parte desta demanda.

## Alternativas

| Alternativa | Avaliação |
|---|---|
| Biblioteca padrão e configuração versionada, recomendada | Aproveita o Python disponível e permite executar sem rede ou instalação de ferramentas |
| uv e lock desde já | Acrescenta ferramenta e instalação; ainda não há dependências a resolver |
| Apenas documentar python -m venv | Menos código, mas não confere versão, vínculo com o checkout ou preservação de um destino existente |

Não criar pacote de aplicação, diretórios vazios ou abstração de gerenciadores de ambiente. O consumidor real da configuração será o script de bootstrap.

## Contrato de configuração

O pyproject.toml terá metadados do projeto e a única fonte executável da versão exigida:

```toml
[project]
name = "banking-data-platform"
version = "0.1.0.dev0"
requires-python = "==3.12.10"
dependencies = []
```

A versão do projeto identifica desenvolvimento não publicado; não constitui distribuição de produto. Não definir backend de build, instalar o próprio repositório ou gerar lock nesta entrega. Esses mecanismos entram quando houver pacote instalável ou dependências reais.

O bootstrap lerá TOML com tomllib. A primeira implementação aceitará apenas a restrição exata `==X.Y.Z`; expressão diferente ou configuração ausente/inválida produzirá erro explícito. Não implementar resolvedor genérico de versões. CPython e release final são condições do bootstrap; caminhos pessoais e segredos não entram na configuração.

## Interface e comportamento

Uma única entrada: `scripts/bootstrap.py`, com os subcomandos `check` e `create`. A raiz será derivada da localização do script, não do diretório corrente. O único destino será .venv na raiz desse checkout; não haverá opção de destino arbitrário.

| Condição | check | create |
|---|---|---|
| Configuração inválida ou interpretador chamador incompatível | Falhar antes de modificar qualquer arquivo | Mesmo comportamento |
| .venv ausente | Falhar, indicando ausência | Criar e conferir o resultado |
| .venv válida | Confirmar sem modificar | Reutilizar sem modificar |
| Destino é arquivo, link ou junction | Falhar sem seguir o redirecionamento | Mesmo comportamento |
| Diretório existente incompleto ou incompatível | Falhar, indicando o problema | Falhar sem reparar, limpar ou atualizar |
| Criação falha | Não se aplica | Informar falha; não apagar automaticamente o destino parcial |

Uma .venv válida terá executável Python, pyvenv.cfg, versão e implementação exigidas, isolamento de pacotes globais e sys.prefix correspondente ao destino esperado. O script conferirá a estrutura antes de invocar o interpretador do ambiente. A inspeção do interpretador usará subprocesso com lista de argumentos, timeout de 15 segundos e opções `-I -B`, sem shell intermediário.

Criar com `venv.EnvBuilder(with_pip=False, system_site_packages=False, clear=False, upgrade=False, upgrade_deps=False)`, somente quando o destino não existir. Não invocar ensurepip, pip, instaladores ou rede. Se o ambiente atual contém pip, preservá-lo; a presença de pip não será condição de validade.

Retornar código 0 em sucesso, 1 em falha operacional/configuração e 2 em uso incorreto da interface. A saída deve identificar ação, resultado e versão sem depender de texto de traceback. Não gerar logs em disco. A conferência é de um ambiente de desenvolvimento confiável, não atestado de integridade do binário ou sandbox de segurança.

Criação será sequencial; coordenação entre processos concorrentes permanece fora do escopo. A documentação deverá instruir um único executor por checkout durante create. Uma .venv não será movida ou copiada entre worktrees.

## Arquivos da implementação

| Arquivo | Responsabilidade |
|---|---|
| pyproject.toml | Metadados mínimos e versão de Python exigida |
| scripts/bootstrap.py | check/create, validação e criação controlada |
| tests/test_bootstrap.py | Casos reais de configuração, preservação, criação e falha |
| .gitattributes | LF explícito para Python, TOML e Markdown, motivado pelo core.autocrlf=true observado |
| README.md e docs/development.md | Comandos e limites comprovados após implementação |
| AGENTS.md e esta especificação | Instruções de verificação, evidências e próximo passo |

A implementação não alterará .gitignore, configurações globais, Friedman ou o conteúdo da .venv existente. As regras de fim de linha não autorizarão renormalização em massa do histórico. Não criar CI, hooks, src/banking_data/, skills ou infraestrutura nesta entrega.

## Critérios de aceitação

| ID | Comportamento verificável |
|---|---|
| AC-01 | Ler a versão de pyproject.toml; rejeitar configuração ausente, TOML inválido e expressão não suportada antes de escrever |
| AC-02 | Rejeitar interpretador incompatível sem criar ou alterar o destino |
| AC-03 | check aceitar a .venv válida e manter inventário/hash dos arquivos inalterados |
| AC-04 | check falhar quando o destino não existir, sem criá-lo |
| AC-05 | create produzir uma .venv real isolada em checkout temporário sem instalar pacotes |
| AC-06 | Repetir create sobre ambiente válido sem modificar arquivos |
| AC-07 | Preservar arquivo ou diretório existente inválido; rejeitar link/junction |
| AC-08 | Tratar falha e timeout na inspeção; não substituir um destino parcial após erro |
| AC-09 | Funcionar a partir de outro diretório corrente e em caminho temporário com espaços |
| AC-10 | Não chamar rede, instalador ou Git mutável; testes via unittest da biblioteca padrão |

Usar checkouts temporários para criação e falhas, sem apagar ou renomear a .venv do autor. O teste de criação deve usar venv real; mocks ficam limitados a falhas como timeout ou características de link que o ambiente de teste não permita criar. Registrar quais casos foram executados e quais foram simulados. Validar inicialmente Windows; outros sistemas não serão anunciados como comprovados sem execução.

## Comandos de verificação

Comandos disponíveis no Windows a partir da raiz. create deve reutilizar o ambiente existente; a criação real foi exercitada apenas em diretório temporário:

```powershell
.\.venv\Scripts\python.exe -B scripts/bootstrap.py check
.\.venv\Scripts\python.exe -B scripts/bootstrap.py create
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
git diff --check
```

Em checkout novo sem .venv, o ponto de entrada proposto é `py -3.12 -B scripts/bootstrap.py create`. O launcher não garante o patch: o script deve recusar uma versão diferente da configuração. O responsável deverá disponibilizar um CPython compatível; não haverá download automático nem seleção silenciosa de outro interpretador.

## Entregas, dependências e revisão

| Tarefa | Saída | Dependência e conclusão |
|---|---|---|
| FND-02-S | Especificação e atualização do handoff | Autorização atual; entregar documentos e verificações para revisão |
| FND-02-P | Plano de implementação com arquivos e testes | Aceite desta especificação; plano deve ser revisado antes de executar |
| FND-02-I | Implementação e testes | Escopo e plano aprovados; comandos executados com evidências |
| FND-02-R | Revisão e handoff | Conteúdo identificado; distinguir revisão do executor de revisão independente |

A execução utilizou a branch feat/local-bootstrap no checkout atual, conforme o método aprovado, preservando os documentos pendentes. A branch separa o histórico e não isola filesystem ou permissões. Não foi criado worktree; os testes usam diretórios temporários. Commit e envio exigem autorizações específicas, sem reutilizar as concedidas à FND-01.

## Riscos, evidências e pendências

Riscos: indisponibilidade do patch exigido em outra máquina; criação parcial após falha; restrições do Windows para testes com links; mudanças indevidas do ambiente existente. Tratamento: falhas explícitas, testes temporários, preservação do destino e registro de simulações. O bootstrap não resolve hospedagem, identidade de serviço ou cotas Databricks.

Na fase de planejamento de 03/12/2026, as inspeções retornaram CPython 3.12.10, ambiente virtual ativo, apenas pip 25.0.1 e padrão with_pip=False de EnvBuilder. Nenhum ambiente havia sido criado naquela fase.

A verificação documental transitória executada com a biblioteca padrão leu os sete Markdown públicos e validou 27 links/âncoras locais. Conferiu o escopo de quatro documentos modificados e desta especificação nova, o exemplo TOML proposto, cinco hashes históricos contra o commit 6bb943f e a ausência dos arquivos futuros de implementação. Não detectou problemas de UTF-8, espaços finais, caracteres invisíveis suspeitos ou marcadores de conflito. git diff --check retornou zero. Nenhum arquivo foi adicionado ao índice; a conferência não instalou pacotes nem acessou a rede.

Resultado do planejamento: FND-02-S e FND-02-P foram aprovadas pelo responsável. Naquela fase, a verificação estática conferiu oito Markdown, 30 links locais e os exemplos de código, sem executar o bootstrap. A execução posterior de FND-02-I está registrada abaixo. Não houve revisão técnica independente registrada; commit, envio, PR e merge foram autorizados separadamente em 09/12/2026, conforme o handoff.

Fontes oficiais consultadas em 03/12/2026: [venv](https://docs.python.org/3.12/library/venv.html), [tomllib](https://docs.python.org/3.12/library/tomllib.html) e [pyproject.toml](https://packaging.python.org/en/latest/specifications/pyproject-toml/). A documentação online cobre a série 3.12; não é prova de execução de todos os casos no patch local.

## Evidências da implementação

Execução em 03/12/2026, revalidada em 09/12/2026, Windows e CPython 3.12.10. Base da branch: commit 6bb943f. Implementação publicada no commit cafe90a928edd706134326fe2e6cdf5fc04fe77a; merge identificado no handoff. Não houve instalação de pacotes, acesso ao Databricks, alteração do Friedman ou mudança de configuração global.

| Verificação | Resultado observado |
|---|---|
| RED inicial | Dez testes descobriram a ausência de scripts/bootstrap.py; o primeiro resultado era erro de preparação da fixture |
| RED explícito | A fixture passou a verificar a presença do bootstrap com assert; dez falhas pela implementação ausente antes de criar o script |
| GREEN da tarefa 1 | Dez testes executados: nove passaram e um foi skipped; código de saída zero |
| Suíte completa final | python -B -m unittest discover -s tests -v: dez testes, nove aprovados, um skipped; código zero |
| Symlink real | Skipped por WinError 1314: privilégio de criação indisponível no Windows |
| Criação, reutilização e execução fora da raiz | Teste real em checkout temporário com espaços; ambiente criado sem distribuições instaladas e reutilizado sem alteração de arquivos |
| Junction, falha parcial e respostas de probe | Cenários simulados identificados nos testes; não equivalem a validação operacional dos recursos |
| check no checkout do autor | Código zero; check: valid CPython 3.12.10 |
| create no checkout do autor | Código zero; create: valid CPython 3.12.10, reutilizando o destino existente |
| Preservação | Inventário e hashes dos 861 arquivos da .venv, total de 12.024.634 bytes, idênticos antes/depois; .gitignore também inalterado |
| Verificação documental final | Oito Markdown, 35 links/âncoras locais, TOML e sintaxe Python sem falhas detectadas; quatro arquivos rastreados modificados e seis novos no escopo esperado |
| Fins de linha | git check-attr confirmou text/eol=lf em Python, TOML e Markdown; leitura direta confirmou LF nos arquivos da entrega; git diff --check retornou zero |
| Revalidação em 09/12/2026 | Suíte completa: nove aprovados, um skipped pelo mesmo WinError 1314; check retornou zero. Os 861 arquivos da .venv mantiveram o fingerprint antes/depois e os hashes do script, testes e .gitignore continuam iguais aos registrados |

Os fingerprints agregam caminhos relativos ordenados e hashes SHA-256 de cada arquivo; não incluem timestamps ou permissões. Não são backup do ambiente.

| Conteúdo verificado | SHA-256 |
|---|---|
| Inventário ordenado de caminhos da .venv | 4d4f0bcafe33c0804dae01c5381e1a3fe9314ea1e272da041e89c787dd33a3e9 |
| Pares ordenados de caminho/hash da .venv | c1ccf69af81c4f540bd6b5e6100ad585e3ef1c3a6b1afa2ba2640f65240d5516 |
| .gitignore original | 5d307b695afc2209eb95c5cf8afb1d75ed2f5c1ff48bf9bb5576be86157faed9 |
| scripts/bootstrap.py | dcfef9a38a057b2d97647d96bb88ed4ade7b98e971e58caeb85d4656a394c776 |
| tests/test_bootstrap.py | 93c6feed3cfd9fe2f60b675897065d3952b59bd69b5e3cc9646f244a9a62c77b |

AC-01 a AC-06 e AC-09 possuem cenários reais; AC-07 combina preservação real com junction simulada e symlink skipped; AC-08 usa falhas simuladas. AC-10 combina execução com biblioteca padrão, teste de ambiente novo sem distribuições e inspeção do código, sem instalação ou chamada de rede no bootstrap. Isso não é uma restrição de rede imposta por sandbox.

Revisão técnica realizada pelo executor. A revisão independente do responsável permanece pendente; testes e autoavaliação não serão apresentados como revisão independente. Suporte a outros sistemas e symlink real neste Windows não estão comprovados.

## Handoff

Entrega integrada em 09/12/2026, após autorizações específicas para cada ação:

- Commit cafe90a928edd706134326fe2e6cdf5fc04fe77a, feat: add reproducible local Python bootstrap, enviado na branch feat/local-bootstrap.
- [PR #1](https://github.com/Henri-fernandes/banking-data-platform/pull/1) criado e integrado com merge commit f4c72dc6658f011fa5c91081dceeb6af77a39e50. A branch de origem foi preservada.
- Consulta gh pr view confirmou state MERGED. Após fetch e avanço fast-forward da main local, HEAD e origin/main apontavam para f4c72dc, com árvore limpa.
- No merge, `.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v` retornou zero: nove aprovados e um skipped por WinError 1314. `.\.venv\Scripts\python.exe -B scripts/bootstrap.py check` retornou zero e CPython 3.12.10 válido.

O aceite do responsável e as autorizações Git não constituem relatório técnico independente. O responsável também autorizou avançar ao próximo passo; a [FND-003](0003-verification-ci.md) apresenta a proposta de verificação e CI antes de implementar. As autorizações da FND-002 não serão reutilizadas para commit, envio, PR ou merge da nova entrega.
