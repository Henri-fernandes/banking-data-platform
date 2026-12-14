# DATA-019 — plano de publicação de produtos e calendário

Base Git `138e34e`. O lote local da [DATA-018](0022-modelagem-produtos-contas-gold.md) contém conta corrente, poupança e 90 datas entre 01/01/2026 e 31/03/2026. O responsável pediu avanço após a entrega local. Esta etapa prepara o SQL e as verificações para revisão antes da execução.

| Objeto | Conteúdo e chave lógica |
|---|---|
| `raw.ingestao.produto` | Um artefato com os bytes, o tamanho e o SHA-256 do CSV v1. Chave `id_artefato`. |
| `bronze.cadastro.produto` | Dois registros. Chave composta por artefato e código. |
| `silver.cadastro.produto` | Dois produtos com linhagem. Chave `cd_produto`. |
| `gold.auxiliar.dm_data` | 90 dias, com três fins de mês. Chave `dt_data`. |

A tabela RAW dedicada preserva o contrato de replay cadastral. O carregador da DATA-016 valida a quantidade e o conteúdo completos de `raw.ingestao.artefato`, que contém quatro originais daquele lote. O calendário é civil e mantém o indicador de fim de mês como inteiro 0 ou 1, conforme a base local. As chaves serão conferidas pela reconciliação.

## Execução proposta para autorização

1. Usar OAuth pessoal e warehouse Free existentes. Conferir identidade, host, estado inicial do warehouse e identidade dos namespaces publicados na DATA-016. Confirmar ausência explícita de `gold` e dos novos destinos antes da primeira criação. Em caso de objeto existente ou resposta ambígua, interromper e revisar o estado encontrado.
2. Executar o [SQL 006](../sql/databricks/006_produtos_calendario.sql) por etapa. Criar somente o catálogo `gold`, o schema `gold.auxiliar` e as quatro tabelas Delta listadas. Usar armazenamento padrão. O plano exclui upgrade, novo compute, grants, armazenamento externo e alterações das tabelas cadastradas na DATA-016.
3. Gravar RAW e Bronze e comparar integralmente as duas leituras com o SQLite do lote, incluindo bytes, SHA-256 e chave do artefato. Somente após a igualdade, executar os dois INSERTs restantes. Conferir integralmente os dois produtos na Silver e as 90 datas na Gold. Os três fins de mês devem ser 31/01, 28/02 e 31/03.
4. Registrar cada declaração com o transporte existente e confirmar o encerramento do warehouse se começou parado. Em erro ou resultado incerto, consultar o estado dos objetos e da declaração antes de qualquer retomada. Os INSERTs compõem uma carga inicial e não devem ser repetidos sobre objetos já carregados. O replay deste plano repete apenas os SELECTs de conferência.

## Aceite

Validar localmente a equivalência do SQL com o lote do SQLite. A execução Spark, os privilégios e a capacidade de criar `gold` para essa identidade serão constatados na conta. O executor deve registrar retorno, conteúdo reconciliado e limites. Qualquer falha preserva o resultado parcial para diagnóstico, sem remoção automática.

Verificação local por `.\.venv\Scripts\python.exe -B -`, retorno 0. Foi aplicado o SQL de tabelas e carga em SQLite em memória, com nomes locais, funções binárias equivalentes e uma CTE recursiva para simular a sequência de datas. As quatro tabelas corresponderam integralmente ao lote de origem aberto somente para leitura. O arquivo SQLite permaneceu idêntico. SHA-256 do SQL conferido: `d1b8cf1a95b52fd3cab37f2f0d657f3387685c9ddec84b449acca0ff20ebc014`. A simulação não valida o parser Spark. Nenhuma chamada Databricks foi realizada nesta etapa. Autoavaliação do executor.

## Resultado no Databricks

O responsável respondeu “avance” ao pedido de autorização para criar `gold`, `gold.auxiliar` e as quatro tabelas, usando OAuth e warehouse Free existentes. A execução ocorreu em 14/12/2026, das 18:53:06 às 18:54:30 (São Paulo), a partir da main `2245bc5`.

O executor operacional local `artifacts/data019_execute.py` reutilizou o transporte da DATA-016 e conferiu o hash do SQL antes da autenticação. O preflight confirmou identidade, catálogos e schemas existentes, e ausência de `gold` e das três tabelas com namespaces existentes. Após os CREATEs, foram conferidos o proprietário, o formato Delta e o marcador de versão das quatro tabelas.

O SQLite de origem foi aberto em leitura e seu hash permaneceu idêntico. A primeira carga e a releitura corresponderam integralmente ao lote esperado: um artefato RAW com bytes e SHA-256 iguais aos do CSV, dois registros em Bronze, dois na Silver e 90 datas na Gold. Os fins de mês são 31/01, 28/02 e 31/03. As leituras do calendário usaram páginas de até 25 linhas para respeitar o limite de retorno do transporte. O log confirmou 24 declarações concluídas: seis CREATE, quatro INSERT e 14 SELECT. As últimas sete foram somente SELECT.

O processo retornou 0. O warehouse começou e terminou em STOPPED, confirmado por consulta ao estado. O relatório local `artifacts/data019-execution.json` conserva os identificadores de execução em arquivo ignorado pelo Git. A prova cobre a carga inicial e a releitura do lote fixo. Contas e titularidade seguem como próximo recorte de modelagem da DATA-018. Autoavaliação do executor.
