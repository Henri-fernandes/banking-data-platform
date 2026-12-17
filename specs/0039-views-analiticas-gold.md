# DATA-035 — views analíticas da Gold

O [kit Gold](../sql/databricks/016_gold_consultas.sql) já foi reconciliado no Databricks Free. A proposta publica suas quatro projeções como views reutilizáveis nos schemas existentes. O [catálogo da Gold](../docs/catalogo-gold.md) permanece a referência para as bases de origem e seus grãos. As novas views guardam só as definições das consultas.

| View proposta | Grão e chave | Conteúdo | Linhas na V1 |
| --- | --- | --- | ---: |
| `gold.contas.vw_conta` | Uma linha por `id_conta`. | Produto, quantidade de vínculos de titularidade e quantidade de movimentos. | 3 |
| `gold.credito.vw_contrato` | Uma linha por `id_contrato`. | Cliente, tipo cadastral, modalidade e contagens de parcelas, pagamentos, garantias, renegociações e cobranças. | 6 |
| `gold.mercado.vw_observacao` | Uma linha por `(dt_referencia, cd_serie)`. | Observações de câmbio e juros com série e unidade de origem. | 547 |
| `gold.mercado.vw_posicao` | Uma linha por `(dt_posicao, id_carteira, id_instrumento)`. | Posição informada, nomes de carteira e instrumento, moeda e cotações públicas de compra e venda em colunas separadas. | 10 |

## Contrato e aceite

- Reutilizar cada projeção do kit, com aliases e tipos inalterados. A ordem final fica a cargo da consulta que lê a view. Contagens são quantidades de registros de origem. A ligação com cliente usa a publicação cadastral e as duas cotações de posição são qualificadas pela série e data. Valoração, conversão cambial e indicadores financeiros seguem requisitos próprios.
- Antes da criação, conferir identidade e definições dos destinos existentes e reconciliar as consultas sobre as bases publicadas. Após a criação, conferir as colunas, chaves únicas e conteúdo integral das quatro views contra as quatro consultas do kit. O replay deve verificar as definições e o conteúdo em leitura. Uma colisão de nome ou divergência de conteúdo exige revisão.
- A publicação proposta usa OAuth e warehouse Databricks Free existentes, com as permissões vigentes. As quatro views são os únicos destinos de escrita. Se o warehouse começar parado, confirmar `STOPPED` ao final. A autenticação, a interpretação e as permissões dos novos consumidores seguem em escopo próprio no Friedman e no contrato de acesso.

## Evidência da proposta

Em 17/12/2026, na base Git `d82ba9b`, `.\.venv\Scripts\python.exe -B artifacts/data034_execute.py` retornou 0 em modo local e reproduziu as contagens de 3, 6, 547 e 10 linhas com as chaves esperadas. A [execução remota anterior](0038-catalogo-gold.md) conferiu o kit inteiro e registrou o mesmo SHA-256 do SQL. A preparação cobre o conteúdo das projeções. O DDL e os destinos propostos serão validados após autorização para criar o lote.
