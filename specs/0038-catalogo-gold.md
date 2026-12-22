# DATA-034 — catálogo e consultas da Gold

Os lotes de cadastro, contas, crédito e mercado já foram publicados. Esta entrega reúne os objetos publicados, seus grãos e chaves e consultas para navegar os dados. O [catálogo da Gold](../docs/catalogo-gold.md) liga cada domínio à sua evidência de publicação. O [kit SQL](../sql/databricks/016_gold_consultas.sql) contém quatro consultas somente leitura.

| Consulta | Grão do resultado | Conferência local |
| --- | --- | ---: |
| Contas e seus registros relacionados | Uma linha por conta | 3 contas, 4 titulares vinculados e 12 movimentos |
| Contratos e seus registros relacionados | Uma linha por contrato | 6 contratos, 18 parcelas, 12 pagamentos, 6 garantias, 4 renegociações e 12 cobranças |
| Séries públicas | Uma linha por série e data | 547 observações, com as unidades de origem |
| Posições de tesouraria | Uma linha por carteira, instrumento e data | 10 posições, com compra e venda disponíveis nas três datas |

As consultas de contas e contratos agregam os registros filhos separadamente antes de combinar as tabelas. Isso preserva a unidade de análise em relações de um para muitos. A consulta de contratos liga o cliente também pela publicação cadastral. A consulta de posições qualifica cada cotação pelo código da série e pela data. O kit trabalha com contagens e valores de origem. O escopo cobre o catálogo e as consultas, com permissões de consumo sob o contrato correspondente.

## Verificação

Em 17/12/2026, na base Git `12a46d8`, `.\.venv\Scripts\python.exe -B -` abriu em leitura os oito snapshots SQLite de referência. A conferência comparou os 21 volumes do catálogo aos lotes locais e executou as quatro consultas com nomes físicos adaptados ao SQLite. O comando retornou 0. Confirmou chaves únicas, as contagens da tabela acima e as duas cotações em todas as dez posições. Verificação do executor.

## Conferência no Databricks Free

Em 17/12/2026, na base `16f246a`, `.\.venv\Scripts\python.exe -B artifacts/data034_execute.py` calculou as referências no SQLite. O executor fixou o SHA-256 do SQL em `1749752a2adbde14bb4e080f57f625d5c7f5f095fcf53fe15a50500397fdcc51`. Após autorização do responsável, o modo `--execute` usou o OAuth e o warehouse existentes para executar quatro SELECTs. Cada consulta foi envolvida em uma projeção de contagem e assinatura SHA-256 dos registros, ordenada por hash de linha. As quatro contagens e assinaturas resultantes corresponderam ao lote local, incluindo todos os campos de 3 contas, 6 contratos, 547 observações e 10 posições. A conferência por assinatura cobre conteúdo e multiplicidade. A ordem de apresentação segue as cláusulas `ORDER BY` do kit.

O comando retornou 0 e gravou `artifacts/data034-execution.json`, ignorado pelo Git. O warehouse começou e terminou em `STOPPED`. A execução usou a identidade do responsável. A identidade e as permissões de consumo permanecem em escopo próprio.

## Comando de verificação local

Em 21/12/2026, na base Git `ed40bbf`, o [verificador Gold](../scripts/verify_gold.py) consolidou a conferência local em um comando de leitura. `.\.venv\Scripts\python.exe -B scripts/verify_gold.py` retornou 0 para os 19 objetos do catálogo atualizado e as quatro consultas, com 3 contas, 6 contratos, 547 observações e 10 posições. Confere volumes, chaves e regras técnicas do kit. Os valores resultam dos snapshots disponíveis localmente.

O ensaio com `.\.venv\Scripts\python.exe -B -` retornou 0 e exercitou quatro recusas em memória ou em cópias temporárias, com snapshot ausente, chave duplicada, tentativa de escrita e total de registros vinculados divergente. Os hashes dos oito snapshots originais permaneceram idênticos. A nova execução SQL no Databricks segue vinculada à recuperação do warehouse Free, conforme a [evidência de retentativa](0039-views-analiticas-gold.md#retirada-aprovada).

## Reconstrução local

Em 21/12/2026, na base `d1b3ee3`, `.\.venv\Scripts\python.exe -B scripts/prepare_gold.py` retornou 0 e montou `artifacts/gold-local` a partir das capturas congeladas do IBGE e do SGS e dos fixtures versionados. O [comando](../scripts/prepare_gold.py) usa os carregadores existentes em uma pasta temporária e só publica o diretório após a validação. `--output-dir` aceita outro destino novo. `--capture-dir` indica onde buscar os dois arquivos originais. Os hashes esperados no código identificam o recorte publicado e as capturas permanecem em `artifacts`, ignorado pelo Git.

A conferência com `.\.venv\Scripts\python.exe -B -` comparou os oito esquemas SQLite e os dados de 49 tabelas com os snapshots de referência, excluindo os timestamps técnicos de captura e publicação dessa comparação. Os dois conjuntos produziram o mesmo relatório dos 19 objetos e das quatro consultas. Quatro falhas simuladas retornaram erro e preservaram o destino, incluindo captura ausente ou divergente, diretório existente e falha após a geração parcial. A execução cobre o preparo local offline e mantém a pendência de validação SQL no Databricks registrada acima.

## Validação dos vínculos

Em 21/12/2026, na base Git `b9fb6da`, `.\.venv\Scripts\python.exe -B scripts/verify_gold.py` retornou 0 nos snapshots originais e nos reconstruídos. Os relatórios coincidiram nos 19 objetos, nas quatro consultas e nos 29 vínculos. A saída `relacionamentos` registra as linhas conferidas em cada relação. São 18 verificações entre bases cadastrais, de contas, crédito e mercado e 11 verificações de datas no calendário. Tipos de garantia e operações foram conferidos pelos caminhos da Silver.

Um ensaio com `.\.venv\Scripts\python.exe -B -` alterou cópias locais de teste com cinco problemas que preservavam a contagem de linhas. O verificador detectou publicação cadastral divergente, pagamento sem parcela, garantia com tipo inexistente, moeda de operação incompatível e data de operação fora do calendário. O ensaio retornou 0 e os hashes dos oito snapshots usados como referência permaneceram iguais. Autoavaliação do executor, com evidência local.

## Reconciliação por registro

Em 21/12/2026, na base Git `f0cff6c`, a validação das quatro consultas passou a comparar as chaves retornadas com as chaves de origem. As sete contagens de registros associados são conferidas por conta ou contrato. As cotações de cada posição são comparadas pelas séries SGS 10813 (compra) e 1 (venda) na data da posição.

`.\.venv\Scripts\python.exe -B scripts/verify_gold.py` retornou 0 em `artifacts` e com `--artifacts artifacts/gold-local`. Os relatórios foram idênticos. Um ensaio com `.\.venv\Scripts\python.exe -B -` alterou apenas o SQL em memória e confirmou a rejeição de quatro desvios: titulares redistribuídos entre contas, pagamentos redistribuídos entre contratos, cotação de venda na coluna de compra e chaves de conta substituídas. Os dois primeiros desvios preservaram as somas originais. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows, incluindo testes de transporte remoto simulado.

Evidência local do executor. A [conferência dos resultados no Databricks após a retirada das views](0039-views-analiticas-gold.md#retirada-aprovada) continua pendente de recuperação do warehouse Free.

## Dicionário de colunas

Em 21/12/2026, na base Git `169a2a7`, a documentação passou a incluir o [dicionário](../docs/dicionario-gold.md) dos 19 objetos da Gold e das duas referências na Silver. Ele registra colunas em ordem de projeção, tipos SQL, significado e origem direta das views. Os grãos, as chaves e os volumes estão no [catálogo](../docs/catalogo-gold.md).

A conferência local com `.\.venv\Scripts\python.exe -B -` retornou 0. Comparou nome, ordem e tipo das 136 colunas com os SQLs versionados e os planos de publicação de crédito, eventos de crédito, mercado e tesouraria. Também conferiu a cobertura do inventário e os destinos dos links relativos. Essa verificação do executor cobre a documentação e o esquema versionado. A conferência do metadado atual no workspace permanece sujeita às condições operacionais do Databricks.

## Exportação dos snapshots

Em 21/12/2026, na base Git `b100d6e`, `.\.venv\Scripts\python.exe -B scripts/export_gold.py` retornou 0 e gravou `artifacts/gold-csv.zip`, ignorado pelo Git. O ZIP contém 21 CSVs e 1.148 linhas de dados. As bases Gold e as duas referências Silver são exportadas pela mesma conexão SQLite usada para validar a origem. O manifesto vincula os arquivos aos objetos e registra volumes, hashes e o relatório de validação.

O ensaio com `.\.venv\Scripts\python.exe -B -` retornou 0. Os ZIPs obtidos dos snapshots originais e reconstruídos coincidiram byte a byte neste ambiente. Cabeçalhos, volumes e hashes dos 21 CSVs foram conferidos e os 16 snapshots de entrada permaneceram intactos. Destino existente, snapshot ausente, falha após escrita parcial e colisão na publicação foram recusados. A suíte local `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows. A evidência do executor cobre a exportação local e preserva a pendência de nova conferência SQL no Databricks Free.

## Banco SQLite único

Em 21/12/2026, na base Git `1af4427`, `.\.venv\Scripts\python.exe -B scripts/export_gold.py --format sqlite` retornou 0 e gerou `artifacts/gold.sqlite3` com 21 tabelas e 1.148 linhas. O exportador conferiu o conteúdo das tabelas, a integridade do banco e os resultados completos das quatro consultas do kit. O banco usa os nomes qualificados como identificadores únicos e preserva os decimais como texto.

O ensaio com `.\.venv\Scripts\python.exe -B -` retornou 0. As 21 tabelas corresponderam aos CSVs, os snapshots preparados produziram o mesmo SQLite byte a byte neste ambiente e a exportação padrão em ZIP continuou idêntica. A chave composta de posições recusou duplicidade, um resultado divergente do kit impediu a publicação e um destino existente foi preservado. A junção de exemplo do catálogo retornou os quatro vínculos previstos. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows. Evidência local do executor.

## Reconstrução sem arquivos de captura locais

Em 21/12/2026, na base Git `fc278bf`, `.\.venv\Scripts\python.exe -B scripts/prepare_gold.py --public-sources --output-dir artifacts/gold-publico` retornou 0. A execução consultou o IBGE e as quatro séries do SGS. Os envelopes reconstruídos corresponderam aos hashes da publicação e foram processados em memória. As datas nos envelopes identificam as capturas históricas verificadas.

O ensaio com `.\.venv\Scripts\python.exe -B -` retornou 0. Usou uma cópia temporária dos arquivos versionados com o script atualizado, sem `artifacts` inicial. `scripts/prepare_gold.py --public-sources` gerou os oito snapshots, com relatório idêntico ao da preparação offline. A exportação reproduziu os 21 CSVs e o ZIP byte a byte. O ensaio recusou um timeout no IBGE e uma resposta divergente do SGS antes de publicar. Também confirmou que a ausência de arquivos no modo offline não dispara rede. `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows. Evidência do executor, com chamadas reais às fontes e falhas simuladas.
