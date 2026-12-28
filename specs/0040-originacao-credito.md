# DATA-036 — originação de crédito

Proposta de 21/12/2026, aprovada para implementação local em 22/12/2026. Os lotes de crédito começam no contrato e permitem acompanhar parcelas, pagamentos, garantias, renegociações e cobranças. Este lote acrescenta a etapa anterior, com propostas, decisões registradas e os vínculos com os contratos já publicados. [Base de crédito](0034-base-credito.md) · [Eventos de crédito](0035-eventos-credito.md)

## Recorte e fontes

Usar três CSVs sintéticos versionados, com datas de março de 2026 e clientes PF e PJ da publicação cadastral de 31/03/2026. A proposta reaproveita o calendário existente, as duas modalidades publicadas e os seis contratos. A referência de 31/03 identifica o lote cadastral usado na junção. As informações cadastrais servem para identificar o cliente no fixture, sem inferir o cadastro que estava disponível no dia de cada evento.

| Tabela Silver proposta | Grão e chave | Campos de origem e volume |
| --- | --- | --- |
| `silver.credito.proposta` | Uma solicitação, chave `id_proposta`. | 12 propostas. Cliente e publicação, modalidade, data, valor solicitado em `DECIMAL(18,2)` e moeda. |
| `silver.credito.decisao` | Uma decisão registrada, chave `id_decisao`. | 13 eventos. Proposta, data e resultado informado. Para demonstrar o histórico, duas propostas teriam mais de uma decisão e uma ficaria sem decisão. |
| `silver.credito.proposta_contrato` | Um vínculo de origem por contrato, chave `id_contrato`. | 6 vínculos. Proposta, decisão associada e contrato existente. As outras seis propostas ficariam sem contrato no fixture. |

O valor solicitado vem do CSV e tem significado próprio. O valor contratado continua em `ft_contrato`. Os rótulos de decisão são dados sintéticos de entrada. Critérios de aprovação, elegibilidade, precificação, regras de crédito e indicadores dependem de requisitos versionados do responsável.

## Relacionamentos e validação

- A proposta referencia o cliente pelo par `(id_cliente, id_publicacao_cliente)` e a modalidade por `cd_modalidade`. As datas da proposta e da decisão pertencem ao calendário publicado.
- A decisão referencia a proposta. A cronologia do fixture exige data da proposta menor ou igual à da decisão. O histórico fica completo mesmo quando há mais de uma decisão para a mesma proposta.
- O vínculo aponta para a decisão específica registrada no fixture e exige que ela pertença à proposta indicada. Cliente, publicação, modalidade e moeda devem coincidir entre a proposta e o contrato. A data da decisão vinculada deve ser anterior ou igual à contratação. A associação é explícita no CSV, sem escolha automática da decisão mais recente.
- Cabeçalhos, tipos, chaves, datas e vínculos são conferidos antes da publicação local. O recorte deve reconciliar 12 propostas, 13 decisões e seis vínculos, preservando uma proposta sem decisão e seis sem contrato. O replay deve produzir o mesmo conteúdo e preservar as bases de referência.

## Camadas, acesso e etapas

O desenho usa `raw.ingestao.credito_originacao` para os três originais e replica os três nomes de negócio nos schemas `bronze.credito` e `silver.credito`. RAW preserva bytes e hash. Bronze registra os dados de origem com artefato e número do registro. Silver mantém essa linhagem nos registros tipados e validados. [Convenção de nomes](../docs/decisions/0001-layer-catalog-naming.md)

A etapa local usa [CSVs](../fixtures/credito_originacao/), [DDL SQLite](../sql/local/011_credito_originacao.sql) e [carregador](../scripts/credito_originacao.py). As consultas de exploração podem usar as bases Silver. A decisão sobre novos objetos Gold depende de um consumidor ou contrato de acesso identificado.

Uma publicação futura no Databricks depende de autorização própria e do warehouse Free disponível. O plano deve listar os destinos RAW, Bronze e Silver e verificar as permissões existentes antes de executar. Grants de consumo e integração com o Friedman são decisões de escopo próprio. [Responsabilidades e acesso](../docs/architecture.md#responsabilidades-e-integração)

## Conferência da proposta

Em 21/12/2026, na base Git `b79c239`, `.\.venv\Scripts\python.exe -B -` retornou 0 ao ler os snapshots existentes. Os seis contratos encontram cliente na mesma publicação e modalidade cadastrada. Para cada contrato, a simulação encontrou no calendário uma data dois dias antes e outra um dia antes da contratação, demonstrando espaço para os eventos de origem. O ensaio cobre PF e PJ e comprova a viabilidade dos vínculos locais.

## Carga local

Em 22/12/2026, na base Git `80b7050`, o comando abaixo retornou 0 na carga e no replay. Ele usa os snapshots de crédito e de clientes em leitura e gera `artifacts/credito_originacao.sqlite3` com sete tabelas e três arquivos de origem preservados. As três tabelas tipadas usam os nomes locais `silver_proposta`, `silver_decisao` e `silver_proposta_contrato`.

```powershell
.\.venv\Scripts\python.exe -B scripts/credito_originacao.py
```

`--credito-db`, `--clientes-db` e `--database` selecionam os arquivos de referência e o destino. No exemplo sintético, `PROP-001` foi recusada em 10/03 e aprovada em 11/03. A decisão de 11/03 é a ligada a `CTR-001`. Cada decisão permanece consultável separadamente.

`.\.venv\Scripts\python.exe -B -` retornou 0 em banco temporário. Conferiu conteúdo RAW, 12 propostas, 13 decisões, seis vínculos, duas propostas com mais de uma decisão, uma sem decisão e seis sem contrato. Recusou nove entradas inválidas, incluindo duplicidade, precisão excessiva, cronologia, publicação, decisão de outra proposta e divergência com o contrato. O replay deixou os bytes do destino estáveis e recusou um destino alterado. Os hashes das duas referências foram preservados. A suíte `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0, com 118 testes aprovados e um skip de symlink no Windows. Autoavaliação do executor. A publicação no Databricks aguarda autorização e execução própria.

## Plano Databricks

Em 22/12/2026, na base Git `771d607`, o [publicador](../scripts/databricks_credito_originacao.py) preparou os sete destinos. `raw.ingestao.credito_originacao` recebe os três originais. `bronze.credito` e `silver.credito` recebem `proposta`, `decisao` e `proposta_contrato`. O plano usa tabelas Delta, parâmetro para cada valor carregado e inserção somente de chaves ausentes. A execução exige os schemas e o calendário existentes. Antes de escrever, confere as modalidades e os contratos da Gold, os clientes da publicação cadastral e os metadados e conteúdos dos destinos presentes. O replay confere as sete tabelas em leitura.

```powershell
.\.venv\Scripts\python.exe -B scripts/databricks_credito_originacao.py
```

O comando retornou 0 e gravou `artifacts/databricks_credito_originacao_plan.json`, ignorado pelo Git, com SHA-256 `1cd7bd4e535852cec4d3f27812c36698a088acf23fbeed5cf94801b2127b8426`. `--execute`, perfil, host, warehouse e o hash revisado são necessários somente na execução autorizada. Um hash incorreto foi rejeitado com retorno 1 antes da criação do cliente.

`.\.venv\Scripts\python.exe -B -` retornou 0 com cliente simulado. Conferiu as sete criações, as sete cargas, a retomada após a primeira criação e o replay sem escritas. Cinco situações bloquearam a carga antes de escrever: cliente ausente, calendário apenas até março, contrato divergente, schema ausente e conteúdo divergente em destino existente. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 aprovações e um skip de symlink no Windows.

O ensaio cobre o fluxo local e o protocolo simulado. A execução das declarações no Databricks, a disponibilidade do warehouse Free e as permissões reais ficam para a publicação autorizada. A retomada pressupõe um escritor e reconciliação dos destinos já gravados.

## Tentativa autorizada de publicação

Em 22/12/2026, na base Git `5c8afab`, o responsável autorizou o uso do OAuth pessoal e do warehouse Free existentes para publicar as sete tabelas. `.\.venv\Scripts\python.exe -B scripts/databricks_credito_originacao.py --execute`, com os argumentos locais autorizados e o hash revisado, retornou 1. O warehouse começou e terminou em `STOPPED`. A tentativa terminou antes de obter um ID de declaração SQL e registrou zero escritas.

A conferência com `.\.venv\Scripts\python.exe -B -` retornou 1. Consultou os sete destinos no Unity Catalog antes e depois da tentativa de partida. A API do warehouse recusou a partida com `Cannot create the resource, please try again later`. O estado permaneceu `STOPPED`, com zero declarações SQL e zero destinos presentes antes e depois. A causa da recusa permanece indeterminada.

Os relatórios sanitizados ficaram em `artifacts/databricks_credito_originacao_report.json` e `artifacts/databricks_credito_originacao_retry.json`. A publicação continua pendente de o warehouse Free aceitar a partida e o SQL. A próxima execução deve repetir a conferência dos destinos e usar o plano revisado. O lote SQLite está disponível para consulta local.

Em 22/12/2026 às 11h05 BRT, na base Git `c1a0e48`, `.\.venv\Scripts\python.exe -B -` reconstruiu o mesmo plano e retornou 1 na nova tentativa autorizada. A API de partida devolveu novamente `Cannot create the resource, please try again later`. A conferência no Unity Catalog retornou zero destinos antes e depois. Nenhuma declaração SQL foi aceita e o warehouse permaneceu `STOPPED`. O relatório sanitizado ficou em `artifacts/databricks_credito_originacao_retry_20261222_manha.json`. A execução depende da recuperação do warehouse.

## Consultas locais

O [kit SQL](../sql/local/012_originacao_consultas.sql) lê dois arquivos SQLite. A primeira consulta mostra o histórico por proposta e decisão, incluindo uma linha com decisão nula para cada proposta sem decisão. A segunda mostra os seis contratos vinculados, a decisão escolhida na origem e os valores solicitados e contratados.

Para executar o kit na raiz do projeto com os snapshots padrão:

```powershell
@'
from contextlib import closing
from pathlib import Path
import sqlite3

lote = Path("artifacts/credito_originacao.sqlite3").resolve()
base = Path("artifacts/credito.sqlite3").resolve()
kit = Path("sql/local/012_originacao_consultas.sql").read_text(encoding="utf-8")
with closing(sqlite3.connect(lote.as_uri() + "?mode=ro", uri=True)) as db:
    db.execute("ATTACH DATABASE ? AS credito", (base.as_uri() + "?mode=ro",))
    for sql in (part for part in kit.split(";") if part.strip()):
        result = db.execute(sql)
        print(" | ".join(col[0] for col in result.description))
        for row in result:
            print(row)
'@ | .\.venv\Scripts\python.exe -B -
```

Em 22/12/2026, na base Git `06ca4ea`, `.\.venv\Scripts\python.exe -B -` retornou 0. Em leitura, conferiu 14 linhas no histórico, incluindo as 13 decisões e a proposta sem decisão. Confirmou seis decisões vinculadas e seis contratos na segunda consulta. A recusa anterior da `PROP-001` ficou no histórico e só a decisão seguinte apareceu vinculada. A proposta `PROP-009` demonstrou aprovação sem vínculo. Os dois snapshots permaneceram idênticos byte a byte. Evidência local do executor.

## Consulta em um único SQLite

```powershell
.\.venv\Scripts\python.exe -B scripts/export_gold.py --format sqlite --with-originacao
```

O comando produz `artifacts/gold-originacao.sqlite3` com as 21 bases do pacote padrão e as três tabelas locais de originação. Ele reconstrói a originação a partir dos CSVs versionados e do cadastro e crédito do mesmo diretório de snapshots. `--artifacts` indica outro diretório de entrada. As três tabelas usam os nomes completos entre aspas duplas, por exemplo `"silver.credito.decisao"`. O arquivo é destinado a consultas locais.

Em 22/12/2026, na base Git `43a2927`, o comando retornou 0 com 24 tabelas e 1.179 linhas. Conferiu o conteúdo de cada tabela e as seis consultas dos kits Gold e originação antes da publicação. `.\.venv\Scripts\python.exe -B -` retornou 0 ao reproduzir o pacote em `artifacts/gold-local`, que não tem um SQLite de originação. Também comparou os formatos padrão byte a byte, conferiu a junção com `CTR-001` e recusou entrada ausente e combinação com CSV. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows. Evidência do executor.

## Preparação do notebook Serverless

Em 23/12/2026, na base Git `db13a32`, o [gerador de originação](../scripts/notebook_credito_originacao.py) reutilizou o adaptador Serverless aplicado aos [recebimentos](0041-recebimentos-credito.md#publicação-por-notebook-serverless). O notebook conserva o hash `1cd7bd4e535852cec4d3f27812c36698a088acf23fbeed5cf94801b2127b8426`, os sete destinos e a conferência dos contratos, modalidades e clientes da publicação de referência.

```powershell
.\.venv\Scripts\python.exe -B scripts/notebook_credito_originacao.py
```

O comando retornou 0 e gerou `artifacts/databricks_credito_originacao_notebook.py` em modo de releitura. Para habilitar a carga no notebook gerado, `--expected-plan-sha256` exige o hash revisado. O ensaio local com sessão Spark simulada executou o fonte gerado. Registrou sete criações, sete cargas e uma segunda passagem sem escritas. Um cliente ausente bloqueou todas as escritas, e o gerador recusou um hash divergente. O notebook de recebimentos com o mesmo hash permaneceu idêntico byte a byte. A suíte local teve 118 testes aprovados e um skip de symlink no Windows. A execução do notebook de originação no workspace aguarda autorização.

## Publicação por notebook Serverless

Em 28/12/2026, na base Git `05d6804`, o responsável autorizou a publicação e o OAuth do perfil existente foi renovado. O gerador confirmou o hash revisado e produziu o notebook de carga. A conferência pelo Unity Catalog apontou zero destinos antes da execução. O notebook Serverless executou sete criações e sete cargas.

| Camada | Conteúdo reconciliado |
| --- | --- |
| RAW | Três arquivos em `raw.ingestao.credito_originacao`. |
| Bronze | 12 propostas, 13 decisões e seis vínculos. |
| Silver | 12 linhas em `silver.credito.proposta`, 13 em `silver.credito.decisao` e seis em `silver.credito.proposta_contrato`. |

O notebook comparou todas as linhas com o plano na segunda passagem, em modo somente leitura. A API confirmou a identidade, os metadados e as colunas das sete tabelas. O SQL warehouse existente permaneceu `STOPPED`.
