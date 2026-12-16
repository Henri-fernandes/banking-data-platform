# DATA-028 — dimensões de cliente e produto na Gold

Esta entrega completa as referências cadastrais para as [views de contas e titularidade](0031-gold-cadastro-contas.md). A proposta usa duas views no schema `gold.cadastro` e reaproveita a Silver publicada. Cliente e produto são sintéticos. Os atributos geográficos vêm da referência pública de UFs do IBGE já incorporada ao [lote B](0020-layer-domain-execution.md). O catálogo de produtos vem do [lote de produtos](0023-produtos-databricks.md).

| View proposta | Grão e chave | Campos e volume inicial |
| --- | --- | --- |
| `gold.cadastro.dm_cliente` | Uma linha por cliente. Chave `id_cliente`. | `id_cliente`, `tp_cliente`, `cd_uf`, `sg_uf`, `nm_uf`, `cd_regiao`, `nm_regiao`, `id_publicacao`, `dt_referencia`, `nr_revisao`, `id_artefato_cliente`, `id_artefato_uf`. Esperadas 300 linhas e 27 UFs. |
| `gold.cadastro.dm_produto` | Uma linha por produto. Chave `cd_produto`. | `cd_produto`, `nm_produto`, `cd_categoria`, `id_artefato`. Esperadas 2 linhas, `CC` e `POUP`. |

## Relacionamentos e publicação de referência

- `dm_cliente` projeta `silver.cadastro.cliente_uf` para o `id_publicacao` usado pelos titulares, correspondente à revisão 1 de 31/03/2026. A versão inicial fixa esse identificador na definição da view. Publicar outra referência exige validar os vínculos antes de mudar a definição. `id_publicacao`, data e revisão identificam a origem. A data fica como atributo de linhagem, com uma linha por cliente em toda a dimensão.
- `gold.contas.conta_titular` liga a `dm_cliente` por `id_cliente` e pela correspondência de `id_publicacao_cliente` com `id_publicacao`. A conferência deve encontrar exatamente um cliente para cada um dos quatro vínculos.
- `dm_produto` projeta `silver.cadastro.produto`. `gold.contas.dm_conta` liga a essa dimensão por `cd_produto` e pela correspondência de `id_artefato_produto` com `id_artefato`. A conferência deve encontrar exatamente um produto para cada uma das três contas.

## Aceite e acesso

Preparar as definições SQL e as consultas de conferência. Comparar todos os campos com as fontes, validar as chaves, os campos obrigatórios, as 27 UFs e as correspondências das contas e dos titulares. Conferir a publicação de referência contra `silver.controle.publicacao`. Usar o Databricks Free após autorização específica para OAuth, warehouse, criação do schema `gold.cadastro` se ausente e criação das duas views. Se houver objetos existentes, conferir identidade e definições antes de reutilizar. Usar os privilégios vigentes. Grants para consumidores e integração com o Friedman seguem em escopo próprio. Se o warehouse começar parado, encerrar em `STOPPED`.

## Evidência da proposta

Em 15/12/2026, na base Git `9f74a0e`, `.\.venv\Scripts\python.exe -B -` abriu em leitura os bancos SQLite de contas, produtos e clientes e retornou 0. Confirmou uma única publicação entre os titulares, revisão 1 de 31/03/2026, 300 clientes únicos em 27 UFs, dois produtos únicos e referência válida para os quatro vínculos e três contas. A conferência cobre as fontes locais e foi feita pelo próprio executor. As definições SQL e a publicação no Databricks dependem da aprovação do recorte.
