# DATA-017: proposta de leitura cadastral para o Friedman

Proposta v1 do Banking Data Platform para revisão pelo responsável dos projetos. Base Git 652689d1d4d7aee0258a14a443dc4c2701700dd3. A [DATA-016](0020-layer-domain-execution.md) publicou o lote B na Silver. A consulta do responsável no Databricks confirmou 300 registros e 300 clientes em cada referência de janeiro a março de 2026.

## Interface proposta

O primeiro caso de consumo responde à pergunta “Qual é o tipo de pessoa e a localização cadastral deste cliente na referência informada?”. A fonte é `silver.cadastro.cliente_uf`. Os identificadores `DEMO-*` pertencem ao conjunto sintético. A referência cadastral é mensal e a geografia usa o snapshot do IBGE capturado em 10/12/2026. A atualização ocorre quando uma publicação reconciliada está disponível. A frequência de atualização do produto permanece em aberto.

A consulta recebe dois parâmetros obrigatórios. `id_cliente` é o identificador cadastral e `dt_referencia` é uma data ISO `AAAA-MM-DD`. Para a data exata, propõe-se usar a maior revisão publicada. A revisão é selecionada antes do filtro do cliente para evitar buscar uma versão anterior quando o registro estiver ausente na revisão vigente.

```sql
WITH referencia AS (
    SELECT MAX(nr_revisao) AS nr_revisao
    FROM silver.controle.publicacao
    WHERE dt_referencia = CAST(:dt_referencia AS DATE)
)
SELECT c.id_cliente, c.dt_referencia, c.tp_cliente,
       c.sg_uf, c.nm_uf, c.nm_regiao, c.nr_revisao, c.id_publicacao
FROM silver.cadastro.cliente_uf AS c
JOIN referencia AS r ON c.nr_revisao = r.nr_revisao
WHERE c.dt_referencia = CAST(:dt_referencia AS DATE)
  AND c.id_cliente = :id_cliente;
```

O resultado esperado é uma linha por cliente na publicação selecionada. Os campos de negócio são textos cadastrais e geográficos, com `tp_cliente` em `PF` ou `PJ`. A referência é uma data, a revisão é um inteiro, e `id_publicacao` é um identificador opaco para rastreabilidade. Exemplo do lote publicado: `DEMO-001` em `2026-01-31` retorna `PF`, `SP`, `São Paulo`, `Sudeste`, revisão 1.

Uma leitura bem-sucedida com zero linhas significa ausência de resultado para aquele par de parâmetros na revisão selecionada. Entrada inválida, múltiplas linhas inesperadas, acesso negado e falha de consulta devem ser tratados como erros distintos da ausência de dados.

## Responsabilidades e validação

A plataforma publica o cadastro com versão, referência e linhagem. O Friedman valida os parâmetros, aplica o escopo autorizado ao executar a consulta e formata a resposta. Data e identificador não conferem autorização. A identidade do consumidor e seu escopo de leitura precisam de aprovação e validação, inclusive um teste de acesso negado, antes da conexão. O primeiro piloto usa apenas dados sintéticos e referência pública. A política para dados reais, os indicadores financeiros e a camada Gold ficam em demandas próprias.

O aceite local cobre o exemplo acima, a ausência de cliente ou data e a seleção da revisão mais recente sem retorno a uma revisão anterior. A execução no Friedman e as permissões na conta são etapas de uma demanda de integração posterior à revisão do contrato.

Conferência local com `.\.venv\Scripts\python.exe -B -` sobre o SQLite do lote B aberto com `mode=ro` e `query_only=ON`. Foram usados aliases para os nomes publicados e comparação textual da data ISO no SQLite. Quatro cenários passaram: cliente encontrado, cliente ausente, referência ausente e uma revisão posterior simulada em que o cliente está ausente. O SHA-256 do snapshot permaneceu idêntico e os links locais passaram. A conferência foi feita pelo executor. O SQL proposto aguarda validação no Databricks com a identidade que o Friedman usará.
