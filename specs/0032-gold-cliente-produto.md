# DATA-028 — dimensões de cliente e produto na Gold

Esta entrega completa as referências cadastrais para as [views de contas e titularidade](0031-gold-cadastro-contas.md). Duas views no schema `gold.cadastro` reaproveitam a Silver publicada. Cliente e produto são sintéticos. Os atributos geográficos vêm da referência pública de UFs do IBGE já incorporada ao [lote B](0020-layer-domain-execution.md). O catálogo de produtos vem do [lote de produtos](0023-produtos-databricks.md).

| View | Grão e chave | Campos e volume inicial |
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

Em 15/12/2026, na base Git `9f74a0e`, `.\.venv\Scripts\python.exe -B -` abriu em leitura os bancos SQLite de contas, produtos e clientes e retornou 0. Confirmou uma única publicação entre os titulares, revisão 1 de 31/03/2026, 300 clientes únicos em 27 UFs, dois produtos únicos e referência válida para os quatro vínculos e três contas.

## Evidência da publicação

O responsável aprovou o desenho, o acesso ao OAuth e ao warehouse Free existentes e a criação do schema e das duas views. A execução partiu da base Git `74149c9`. Na simulação, `.\.venv\Scripts\python.exe -B artifacts/data028_execute.py` retornou 0. O script executou em SQLite as projeções do [DDL 013](../sql/databricks/013_gold_cadastro.sql) e as junções da [validação 014](../sql/databricks/014_gold_cadastro_validacao.sql), com as fontes locais abertas em leitura.

Com `--cli <CLI existente>`, o mesmo comando retornou 0 no Databricks. Confirmou a ausência inicial do schema, validou as projeções e os vínculos e criou `gold.cadastro` e as duas views. Tipo, proprietário, comentário, assinatura e definição corresponderam ao DDL. A leitura comparou a contagem de chaves e o conteúdo de todos os campos por SHA-256, com ordenação determinística dos hashes de linha. O resultado correspondeu a 300 clientes e dois produtos locais. A publicação de março, os quatro vínculos de titularidade e as três contas passaram na validação de referências. Os hashes dos SQLs e os resultados ficaram em `artifacts/data028-execution.json`, ignorado pelo Git. O warehouse começou e terminou em `STOPPED`. Autoavaliação do executor com as permissões vigentes. [Função SHA-256 no Databricks SQL](https://docs.databricks.com/aws/en/sql/language-manual/functions/sha2)

A segunda execução, com `--read-only --report artifacts/data028-readback.json`, retornou 0. Reconheceu o schema e as duas views existentes, confirmou as mesmas definições, conteúdos e referências e encerrou em `STOPPED`. Um novo recorte de fatos ou datamarts depende dos requisitos de negócio correspondentes.
