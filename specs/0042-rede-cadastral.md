# DATA-038 — regionais e filiais

Em 28/12/2026, o responsável autorizou avançar com novos lotes cadastrais sem confirmação a cada etapa. Este lote permite juntar a conta à filial responsável e à regional da rede. Reutiliza a [base de contas](0025-contas-databricks.md) e a referência de UFs associada à [publicação cadastral](0032-gold-cliente-produto.md).

| Tabela Silver | Grão e chave | Recorte sintético |
| --- | --- | --- |
| `silver.cadastro.regional` | Uma regional, chave `cd_regional`. | Três códigos e nomes da estrutura organizacional. |
| `silver.cadastro.filial` | Uma filial, chave `cd_filial`. | Quatro filiais com nome, regional e UF. |
| `silver.cadastro.conta_filial` | Um vínculo por conta, chave `id_conta`. | Três contas atribuídas a duas filiais. |

Três CSVs sintéticos compõem um único recorte cadastral estático. A UF é verificada pela captura IBGE vinculada à publicação de 31/03/2026. O vínculo usa a conta já cadastrada. Duas contas compartilham uma filial e duas filiais ficam sem contas no recorte. O modelo registra a atribuição informada. A regional é um código organizacional de origem e fica disponível para consultas. Permissões por filial, regras de atribuição e histórico de transferências exigem escopo próprio.

RAW preserva bytes e hash. Bronze mantém os campos e o número do registro de origem. Silver valida chaves únicas, UF, regional e referências de conta e filial. Os destinos previstos são `raw.ingestao.rede` e `regional`, `filial` e `conta_filial` em `bronze.cadastro` e `silver.cadastro`. A entrega local usa SQLite e inclui reconciliação e replay.

## Carga local

```powershell
.\.venv\Scripts\python.exe -B scripts/rede_cadastral.py
```

Em 28/12/2026, na base Git `05d6804`, o comando retornou 0 na carga e no replay. `artifacts/rede_cadastral.sqlite3` contém sete tabelas RAW, Bronze e Silver, com três regionais, quatro filiais e três vínculos conta–filial. O carregador aceita `--contas-db` e `--clientes-db` para selecionar as referências.

O ensaio local em banco temporário confirmou as quatro filiais com 2, 0, 1 e 0 contas, os três originais e a estabilidade do arquivo no replay. Recusou UF, regional, conta e filial ausentes, além de conta duplicada. As duas referências ficaram idênticas byte a byte. A suíte `scripts/verify.py` teve 118 testes aprovados e um skip de symlink no Windows. A conferência foi local e a publicação no Databricks permanece pendente.

## Plano Databricks

O [gerador do notebook](../scripts/notebook_rede_cadastral.py) monta o plano com hash `6f4d997e1210506df7ae36b5c8078cba12a911ae1b98b64b1da9825e1223359e`. Ele confere as três contas e seus artefatos, as 27 UFs e o artefato de referência da publicação de 31/03/2026. Também verifica metadados e conteúdo integral dos destinos existentes antes de carregar. O publicador exige os schemas existentes e usa as tabelas exclusivamente do lote.

```powershell
.\.venv\Scripts\python.exe -B scripts/notebook_rede_cadastral.py
```

O comando gera o notebook em modo de leitura. A carga usa `--expected-plan-sha256` com o hash revisado. O ensaio local compilou o fonte, conferiu as sete tabelas e recusou um hash divergente. Uma divergência simulada na lista de UFs bloqueou a escrita. A suíte local retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Publicação por notebook Serverless

Em 28/12/2026, na base Git `f7624ad`, a conferência do Unity Catalog encontrou os schemas e zero destinos deste lote. O notebook foi importado com o hash revisado e o código exportado coincidiu com o fonte gerado. A execução Serverless confirmou as referências, registrou sete criações e sete cargas e comparou o conteúdo integral em segunda passagem somente leitura.

RAW contém três arquivos. Bronze e Silver têm três regionais, quatro filiais e três vínculos conta–filial cada. Uma consulta posterior ao Unity Catalog confirmou identidade e colunas dos sete destinos. O SQL warehouse existente permaneceu `STOPPED`.
