"""Gera o notebook Serverless do lote de estornos de recebimento."""

import credito
import credito_recebimento
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main
import estornos as local


OUTPUT = credito.ARTIFACTS / "databricks_estornos_notebook.py"
RAW = "raw.ingestao.estornos"
REFERENCE = "silver.credito.recebimento"
MARKER = "bdp.estornos.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    recebimentos = local.referencia(credito_recebimento.DATABASE)
    data = local.preparar(payloads, recebimentos)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_estornos"]) != 2 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [3, 4]:
        raise ValueError("volume diferente do lote de estornos")

    tables, _ = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_estornos")
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        reference=REFERENCE,
        recebimentos=recebimentos,
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_estorno_references(client, plan):
    name = plan["reference"]
    info = client.lookup("tables", name)
    if (not info or info.get("full_name") != name or info.get("owner") != client.user
            or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
        raise ValueError(f"metadados de referência divergentes: {name}")
    rows = client.sql(
        f"SELECT id_recebimento, CAST(dt_recebimento AS STRING) AS dt_recebimento, cd_moeda, id_artefato "
        f"FROM {name} ORDER BY id_recebimento"
    )
    expected = [
        {"id_recebimento": receipt, "dt_recebimento": data, "cd_moeda": moeda, "id_artefato": artefato}
        for receipt, (data, moeda, artefato) in sorted(plan["recebimentos"].items())
    ]
    if rows != expected:
        raise ValueError(f"recebimentos de referência divergentes: {name}")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_estorno_references,
         publish_batch=publisher.publish_existing_tables)
