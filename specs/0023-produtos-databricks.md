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
