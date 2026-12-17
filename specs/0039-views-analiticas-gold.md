# DATA-035 — decisão sobre as consultas da Gold

As quatro consultas ficam no [kit SQL](../sql/databricks/016_gold_consultas.sql), já conferido no Databricks Free. Os objetos abaixo foram avaliados na proposta inicial e sua criação foi retirada do escopo. O [catálogo da Gold](../docs/catalogo-gold.md) registra as bases publicadas e seus grãos.

| Nome avaliado | Grão e chave | Conteúdo disponível no kit | Linhas verificadas |
| --- | --- | --- | ---: |
| `gold.contas.vw_conta` | Uma linha por `id_conta`. | Produto, quantidade de vínculos de titularidade e quantidade de movimentos. | 3 |
| `gold.credito.vw_contrato` | Uma linha por `id_contrato`. | Cliente, tipo cadastral, modalidade e contagens de parcelas, pagamentos, garantias, renegociações e cobranças. | 6 |
| `gold.mercado.vw_observacao` | Uma linha por `(dt_referencia, cd_serie)`. | Observações de câmbio e juros com série e unidade de origem. | 547 |
| `gold.mercado.vw_posicao` | Uma linha por `(dt_posicao, id_carteira, id_instrumento)`. | Posição informada, nomes de carteira e instrumento, moeda e cotações públicas de compra e venda em colunas separadas. | 10 |

## Critério para uma view adicional

Registrar o consumidor, a consulta recorrente ou o limite de acesso que a view precisa oferecer. Definir grão, colunas, permissões e comportamento esperado antes da publicação. Consultas de conferência e exploração podem permanecer no kit enquanto atendem ao uso atual. Os requisitos do aplicativo continuam no Friedman.

## Revisão do inventário existente

A Gold tem uma tabela Delta de calendário e 20 views. A leitura do DDL e dos planos locais classificou 16 como projeções diretas da Silver. As outras quatro contêm junção ou filtro: `gold.contas.dm_conta`, `gold.cadastro.dm_cliente`, `gold.mercado.ft_cambio` e `gold.mercado.ft_juros`. As 16 projeções são candidatas à revisão de consumo. Sua necessidade depende dos caminhos usados por consultas, aplicações e contratos de acesso.

## Evidência da proposta

Em 17/12/2026, `.\.venv\Scripts\python.exe -B artifacts/data034_execute.py` reproduziu as quatro contagens do kit na base Git `d82ba9b`. A [execução remota anterior](0038-catalogo-gold.md) conferiu o conteúdo integral dessas consultas. Na base `68675da`, `.\.venv\Scripts\python.exe -B -` recompôs as definições dos 20 objetos a partir dos SQLs e dos planos de publicação, com retorno 0. Essa conferência cobre os objetos versionados. O uso efetivo por consumidores ainda requer levantamento próprio.
