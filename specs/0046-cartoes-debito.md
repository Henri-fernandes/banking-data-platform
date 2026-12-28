# DATA-042 — cartões de débito

## Estado da engenharia em 28/12/2026

O fluxo publica lotes demonstrativos no Databricks Free. Cadastro, contas, crédito, mercado e tesouraria têm dados publicados. O cadastro combina clientes sintéticos com UFs públicas do IBGE. Mercado usa séries públicas do Banco Central. Contas, crédito e tesouraria usam dados sintéticos. O catálogo de produtos cadastra conta corrente e poupança. [Catálogo da Gold](../docs/catalogo-gold.md)

O [mapa completo do Unity Catalog](../docs/mapa-unity-catalog.html) mostra os nomes físicos, distingue tabelas de views e apresenta os principais vínculos de negócio. Com o lote de cartões, são **110 objetos** nos quatro catálogos principais, além de **13 objetos** dos pilotos preservados em `workspace`.

```mermaid
flowchart LR
    FONTES["Fontes<br/>CSV sintético · IBGE · BCB"] --> RAW["Raw · 15 tabelas<br/>ingestao.artefato · ingestao.sgs · ingestao.cartoes"]
    RAW --> BRONZE["Bronze · 38 tabelas<br/>cadastro.cliente · referencia.uf<br/>credito.contrato · cartoes.cartao"]
    BRONZE --> SILVER["Silver · 38 objetos<br/>cadastro.conta_titular · contas.movimento<br/>credito.recebimento · cartoes.transacao"]
    SILVER --> GOLD["Gold · 19 objetos<br/>auxiliar.dm_data · cadastro.dm_cliente<br/>contas.ft_movimento · credito.ft_contrato<br/>mercado.ft_posicao"]
    CARGA["Notebook Serverless<br/>Publicação e reconciliação"] --> RAW
    CARGA --> BRONZE
    CARGA --> SILVER
    GOLD --> SQL["Consultas SQL<br/>e exportação local"]
    GOLD -. "Contrato de consumo pendente" .-> FRIEDMAN["Friedman"]
```

| Frente | Situação |
| --- | --- |
| Carga e qualidade | Lotes versionados, com conferência do conteúdo e releitura. Os lotes recentes usam SQLite para verificação local e notebook Serverless para publicação. |
| Gold | 19 objetos documentados. A leitura dos metadados do Unity Catalog confirmou uma tabela gerenciada em `gold.auxiliar` e 18 views distribuídas entre cadastro, contas, crédito e mercado. |
| Operação | Publicação iniciada sob demanda. Warehouse SQL em `STOPPED` na conferência. Agendamento e monitoramento contínuo ainda não foram validados. |
| Repositório | `main` em `6142db8`, com CI aprovado. A automação do GitHub verifica o ambiente e a suíte local. |
| Integração | Leitura externa demonstrada com a identidade pessoal. O contrato do Friedman, a identidade de serviço e a restrição por usuário seguem pendentes. |

A visão geral usa os metadados do Unity Catalog. Os volumes por lote vêm das reconciliações de publicação. [Carga anterior de estornos](0045-estornos-credito.md#publicação-no-databricks-free) · [CI da base 6142db8](https://github.com/Henri-fernandes/banking-data-platform/actions/runs/52366843957)

## Primeiro lote proposto

Cartões de débito abrem um produto novo usando dois vínculos conta–titular já publicados. A proposta usa três CSVs sintéticos com registros de março de 2026. Os volumes são metas do fixture.

| Tabela Silver proposta | Grão e chave | Volume |
| --- | --- | ---: |
| `silver.cartoes.cartao` | Um cartão por `id_cartao`, vinculado ao par `id_conta` e `id_cliente` da titularidade | 3 |
| `silver.cartoes.transacao` | Uma transação informada por `id_transacao`, ligada ao cartão, com data, valor e moeda | 12 |
| `silver.cartoes.evento_cartao` | Um evento de ciclo de vida por `id_evento`, ligado ao cartão, com data e tipo | 5 |

Os vínculos do fixture são `CTA-001` com `DEMO-001` e `CTA-003` com `DEMO-002`. Duas emissões podem usar o mesmo vínculo para representar um cartão substituído. O identificador do cartão é sintético e opaco.

O fluxo usa `raw.ingestao.cartoes` e os mesmos três nomes de negócio em Bronze. Silver confere o par de titularidade, as chaves dos cartões e dos eventos, os tipos e a cronologia em relação à emissão. O aceite prevê rejeitar duplicidade e referência órfã, preservar os três CSVs byte a byte e conferir a releitura. Limites, tarifas, autorização de transações e vínculo com lançamentos de conta dependem de regras ou referências próprias.

## Carga local

```powershell
.\.venv\Scripts\python.exe -B scripts/cartoes.py
.\.venv\Scripts\python.exe -B scripts/notebook_cartoes.py
```

O carregador usa o snapshot `artifacts/contas.sqlite3` como referência e gera `artifacts/cartoes.sqlite3`. Os identificadores `CAR-001` a `CAR-003` são opacos. O exemplo registra compras em BRL com magnitude positiva e eventos de bloqueio, desbloqueio e cancelamento. As duas emissões para `CTA-001` e o cancelamento do primeiro cartão ilustram a substituição no recorte.

Em 28/12/2026, na base Git `6142db8`, a carga e a releitura conferiram três arquivos originais, três cartões, 12 transações e cinco eventos nas sete tabelas locais. Em um banco temporário, a validação confirmou os bytes dos três CSVs, os dois cartões de `CTA-001`, a ligação de todas as transações aos cartões e a integridade das chaves estrangeiras. A releitura preservou os bytes do banco SQLite e a referência de contas ficou idêntica. Foram recusados dez casos inválidos, incluindo titular incorreto, conta de outro produto, ID fora do padrão sintético, duplicidade, cartão órfão e data anterior à emissão. O comando `.\.venv\Scripts\python.exe -B scripts/verify.py` retornou 0 com 118 testes aprovados e um skip de symlink no Windows.

## Preparação para o Databricks Free

O [gerador de notebook](../scripts/notebook_cartoes.py) reconcilia o snapshot SQLite, prepara sete destinos e vincula o plano às referências de contas e titularidade. O hash do plano é `c5b968d8c05ecb31e0c9ecb1b7c226bcf18871db807cb8ddadd02bdd9fce5e73`. O notebook gerado por padrão exige destinos já publicados para fazer a conferência em leitura. Para uma publicação autorizada, `--expected-plan-sha256` com o hash revisado e `--output` com um caminho novo produzem o notebook de escrita.

A inspeção inicial em 28/12/2026 encontrou `raw.ingestao` existente, o destino `raw.ingestao.cartoes` ausente e as duas referências de cadastro como tabelas Delta gerenciadas. Os schemas `bronze.cartoes` e `silver.cartoes` também estavam ausentes e o warehouse SQL estava `STOPPED`.

## Publicação no Databricks Free

Em 28/12/2026, após a autorização do responsável, foram criados `bronze.cartoes` e `silver.cartoes`. O notebook Serverless `3163814038638380` conferiu as referências de contas e titulares, criou e carregou sete tabelas Delta e reconciliou todo o conteúdo com uma segunda passagem somente leitura. RAW recebeu três originais. Bronze e Silver receberam, em cada camada, três cartões, 12 transações e cinco eventos. A inspeção posterior confirmou o esquema das sete tabelas no Unity Catalog e o warehouse SQL permaneceu `STOPPED`.

As consultas podem partir de `silver.cartoes.cartao` e usar `id_cartao` para juntar transações e eventos. Para preservar o grão de cada fluxo, agregue transações e eventos separadamente ao montar uma linha por cartão. Fatos e dimensões na Gold podem ser especificados quando houver uma consulta de consumo definida.
