# DATA-039 — canais de atendimento

Lote de 28/12/2026 para identificar o canal informado em movimentos e propostas. A [base de movimentos](0033-movimentos-conta.md) e a [originação](0040-originacao-credito.md) fornecem os eventos de março de 2026. Os canais e os vínculos vêm de três CSVs sintéticos versionados.

| Tabela Silver | Grão e chave | Linhas |
| --- | --- | ---: |
| `silver.cadastro.canal` | Um canal, por `cd_canal`. | 4 |
| `silver.contas.movimento_canal` | Um canal informado por `id_movimento` no recorte. | 12 |
| `silver.credito.proposta_canal` | Um canal informado por `id_proposta` no recorte. | 12 |

Os códigos representam aplicativo, internet banking, agência e central. O vínculo identifica o evento e seu canal, com linhagem até o CSV. Os canais são atributos declarados, sem inferência a partir do cliente, da filial ou da cobrança. As referências são verificadas por ID e pelo artefato da publicação que forneceu o evento. A carga cobre integralmente os dois conjuntos de eventos deste recorte.

O plano prevê `raw.ingestao.canais` e as três tabelas de negócio em Bronze e Silver. O primeiro estágio reconcilia SQLite e rejeita chaves duplicadas, referência ausente e cobertura incompleta. A publicação confere os schemas, as referências e o conteúdo integral dos destinos, com releitura depois das escritas. O acesso usa a identidade já autorizada no workspace Free, seguindo as permissões existentes. [Arquitetura](../docs/architecture.md#responsabilidades-e-integração)

## Carga e validação local

```powershell
.\.venv\Scripts\python.exe -B scripts/canais.py
```

Em 28/12/2026, na base Git `5ea785f`, a carga exibiu 4 canais, 12 vínculos com movimentos e 12 vínculos com propostas em `artifacts/canais.sqlite3`. Em banco temporário, o replay preservou o arquivo byte a byte. Foram recusados um movimento ausente, uma proposta ausente, um canal desconhecido, uma duplicidade e um vínculo omitido. Os dois bancos de referência ficaram idênticos. A suíte `scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Plano Databricks

O [gerador](../scripts/notebook_canais.py) montou o notebook Serverless com hash `c3717b46e2c6919687c0348382ff8e3f55e79e2135c34ae209f1c9c56dae2991`. O comando padrão gera uma releitura. A carga exige `--expected-plan-sha256` com o hash revisado. A conferência prévia pelo Unity Catalog encontrou os schemas existentes e zero destinos do lote.

## Publicação no Databricks Free

Em 28/12/2026, o notebook Serverless executou sete criações e sete cargas. RAW recebeu três originais. Bronze e Silver receberam, em cada camada, quatro canais, 12 vínculos com movimentos e 12 vínculos com propostas. A segunda passagem do notebook reconciliou todas as linhas com o plano, em modo somente leitura. A conferência pelo Unity Catalog confirmou as sete tabelas e suas colunas. O warehouse SQL permaneceu `STOPPED`.
