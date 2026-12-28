# DATA-040 — meios de recebimento

Lote de 28/12/2026 para registrar o meio informado nos [recebimentos de crédito](0041-recebimentos-credito.md). O recorte tem dois CSVs sintéticos para os dez recebimentos de abril e maio de 2026. Pix, boleto e débito em conta entram como atributos de origem. Os valores e as alocações continuam nas tabelas do lote de recebimentos.

| Tabela Silver | Grão e chave | Linhas previstas |
| --- | --- | ---: |
| `silver.credito.meio_pagamento` | Um meio por `cd_meio`. | 3 |
| `silver.credito.recebimento_meio` | Um meio informado por `id_recebimento` neste recorte. | 10 |

`raw.ingestao.meios` preserva os dois CSVs. Bronze registra os campos originais e Silver preserva a linhagem ao validar códigos, chaves e referências. O lote exige a cobertura dos dez recebimentos e confere seus identificadores e artefatos antes de publicar. A consulta pode juntar a Silver aos recebimentos existentes pelo ID. Tarifas, prazos de compensação e regras de liquidação exigem requisitos próprios.

O plano usa os schemas e a identidade já existentes. A carga compara o conteúdo dos cinco destinos com os dados locais e executa uma releitura. [Arquitetura](../docs/architecture.md#responsabilidades-e-integração)

## Carga e validação local

```powershell
.\.venv\Scripts\python.exe -B scripts/meios_recebimento.py
.\.venv\Scripts\python.exe -B scripts/notebook_meios_recebimento.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, na base Git `e8e4d06`, a carga e o replay retornaram dois artefatos, três meios e dez vínculos. Em banco temporário, o replay e o acesso à referência preservaram os dois arquivos byte a byte. As verificações de integridade e chaves estrangeiras do SQLite passaram. A validação recusou chave duplicada, recebimento ausente, meio desconhecido e cobertura incompleta. O verificador retornou 0 com 118 testes aprovados e um skip por falta de privilégio de symlink no Windows.

## Publicação no Databricks Free

O [gerador](../scripts/notebook_meios_recebimento.py) confirmou o SQLite contra os CSVs e produziu o plano `f12748e66e9d0a5acb845e3a0aa9d7079aa8bc400084fa408fd11f0bc80d9811`. O comando padrão gera uma releitura. Para habilitar a escrita, use `--expected-plan-sha256` com esse hash e um novo caminho em `--output`. A conferência prévia encontrou os três schemas existentes, nenhum dos cinco destinos e o warehouse SQL em `STOPPED`.

Em 28/12/2026, o notebook Serverless `299561049615870` criou e carregou as cinco tabelas Delta. A releitura conciliou o conteúdo integral com o plano. RAW registrou dois artefatos. Cada camada, Bronze e Silver, recebeu três meios e dez vínculos. A conferência posterior pelo Unity Catalog confirmou as cinco tabelas e suas colunas. O warehouse SQL permaneceu em `STOPPED`.

Uma consulta de conferência pode juntar `silver.credito.recebimento` e `silver.credito.recebimento_meio` por `id_recebimento`, e o resultado a `silver.credito.meio_pagamento` por `cd_meio`.
