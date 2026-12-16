# DATA-026 — retirada dos objetos mensais

Em 15/12/2026, o responsável solicitou retirar as tabelas e views com `_mes` no nome. O recorte inclui os objetos do Banking Data Platform em qualquer camada, inclusive os lotes legados no catálogo `workspace`. Colunas do calendário e referências de publicação ficam fora do recorte.

| Objeto publicado | Tipo | Evidência |
| --- | --- | --- |
| `gold.contas.vw_contas_mes` | View | [Publicação DATA-023](0027-contas-mes-databricks.md) |
| `gold.contas.ft_conta_mes` | Tabela Delta gerenciada | [Publicação DATA-025](0029-ft-conta-mes-databricks.md) |

Na base Git `ed196ec`, a busca por `_mes` em `sql`, `scripts` e `tests` encontrou esses dois destinos de criação no Databricks e o protótipo `ft_conta_mes` restrito ao SQLite em memória. O SQL 008 é uma consulta. A definição da view usa o cadastro, o controle de publicações e o calendário. O SQL 010 consulta a view na validação da carga. Os scripts publicados são evidências históricas e ficam fora da sequência de novas cargas.

## Execução no Databricks Free

1. Com acesso autorizado ao OAuth e ao warehouse existentes, registrar o estado inicial do compute e executar o inventário. O metadado lista as relações visíveis à identidade usada. [Referência de `INFORMATION_SCHEMA.TABLES`](https://docs.databricks.com/aws/en/sql/language-manual/information-schema/tables)

   ```sql
   SELECT table_catalog, table_schema, table_name, table_type
   FROM system.information_schema.tables
   WHERE table_catalog IN ('raw', 'bronze', 'silver', 'gold', 'workspace')
     AND instr(lower(table_name), '_mes') > 0
   ORDER BY table_catalog, table_schema, table_name;
   ```

2. Conferir a identidade e o tipo dos objetos encontrados, as dependências visíveis e os consumidores conhecidos. Validar o comentário da view e a propriedade `bdp.contas.posicao.version=1` da tabela contra os registros de publicação. Confirmar vínculo com o projeto e dependências antes de incluir qualquer outro objeto encontrado.
3. Após as verificações, remover os objetos presentes com os comandos explícitos por tipo.

   ```sql
   DROP VIEW gold.contas.vw_contas_mes;
   DROP TABLE gold.contas.ft_conta_mes;
   ```

4. Repetir o inventário, confirmar a ausência dos objetos removidos e registrar o resultado de cada comando. Se o warehouse começou parado, solicitar a parada e confirmar `STOPPED`.

**Estado em 15/12/2026.** Inventário estático concluído. Inventário remoto e remoção pendentes de autorização específica para acesso às credenciais, conforme [AGENTS.md](../AGENTS.md).
