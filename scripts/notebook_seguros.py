"""Gera o notebook Serverless do lote de seguros de varejo."""

import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main
import seguros as local


OUTPUT = credito.ARTIFACTS / "databricks_seguros_notebook.py"
RAW = "raw.ingestao.seguros"
MARKER = "bdp.seguros.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, local.clientes_cadastrados(credito.CLIENTES_DB))
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_seguros"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [2, 6, 5]:
        raise ValueError("volume diferente do lote de seguros")

    tables, _ = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_seguros", domain="seguros")
    target = "silver.seguros.apolice"
    name, _, keys = tables[target]
    fields = {field: publisher.silver_type(field) for field in local.FIELDS["apolice"]}
    tables[target] = (name, {**fields, "id_publicacao_cliente": "STRING", **publisher.LINEAGE}, keys)
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        clients=sorted({row[1] for row in data["silver_apolice"]}),
        publication=credito.PUBLICACAO,
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=publisher.check_references,
         publish_batch=publisher.publish_existing_tables)
