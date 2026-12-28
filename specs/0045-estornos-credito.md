# DATA-041 — estornos de recebimento

Proposta de 28/12/2026 para acrescentar os eventos de estorno aos [recebimentos sintéticos](0041-recebimentos-credito.md). Dois CSVs de maio e junho de 2026 fornecem três motivos e quatro eventos ligados a três recebimentos. Dois eventos apontam para o mesmo recebimento, exercitando a relação de um para muitos.

| Destino Silver | Grão e chave | Linhas previstas |
| --- | --- | ---: |
| `silver.credito.motivo_estorno` | Um motivo por `cd_motivo` | 3 |
| `silver.credito.estorno` | Um evento informado por `id_estorno` | 4 |

`raw.ingestao.estornos` preserva os dois arquivos originais. Bronze registra os campos como recebidos. Silver tipa data e valor, valida as chaves e exige que o recebimento e o motivo existam. Cada evento registra uma magnitude positiva na mesma moeda do recebimento, em data igual ou posterior à dele. São convenções de qualidade do fixture. Os eventos permanecem separados das alocações e parcelas. Qualquer efeito em saldo, compensação ou contabilização depende de uma definição de negócio.

O lote segue a autorização para evolução incremental das bases. A publicação usa os schemas e a identidade existentes no Databricks Free. O notebook confere os recebimentos de referência, reconcilia o conteúdo e repete a leitura dos cinco destinos. [Arquitetura](../docs/architecture.md#responsabilidades-e-integração)

## Verificação local

```powershell
.\.venv\Scripts\python.exe -B scripts/estornos.py
.\.venv\Scripts\python.exe -B scripts/notebook_estornos.py
.\.venv\Scripts\python.exe -B scripts/verify.py
```

Em 28/12/2026, sobre a base Git `074a044`, a carga e a releitura retornaram dois artefatos, três motivos e quatro estornos. Em SQLite temporário, a releitura preservou os bytes do arquivo e o banco de recebimentos de referência permaneceu idêntico. As chaves estrangeiras e os dois eventos para `REC-001` foram conferidos. Seis entradas foram recusadas por duplicidade, recebimento ausente, motivo desconhecido, data anterior, magnitude negativa e moeda inválida. A suíte retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Publicação no Databricks Free

O [gerador](../scripts/notebook_estornos.py) conferiu o conteúdo do SQLite contra os CSVs e produziu o plano `c4836079b54eabc3dcc3b0c88565d31b83567b094fa7763f60f05a385580a2cc`. O modo padrão só lê. Para gerar a versão de escrita, informe o hash em `--expected-plan-sha256` e selecione um novo arquivo com `--output`. A conferência inicial encontrou os schemas existentes, nenhum dos cinco destinos e o warehouse SQL em `STOPPED`.

Em 28/12/2026, o notebook Serverless `299561049615871` criou e carregou cinco tabelas Delta. A releitura somente leitura reconciliou dois originais em Raw, três motivos e quatro estornos em Bronze, e três motivos e quatro estornos em Silver. O Unity Catalog confirmou os metadados das cinco tabelas depois da carga e o warehouse SQL permaneceu `STOPPED`.

Os eventos podem ser consultados junto ao recebimento original por `id_recebimento` e ao motivo por `cd_motivo`. Uma eventual projeção financeira depende da definição do efeito do estorno.
