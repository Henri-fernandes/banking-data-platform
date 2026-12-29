"""Gera o notebook Serverless do lote de transferências Pix."""

import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main
import pix as local


OUTPUT = credito.ARTIFACTS / "databricks_pix_notebook.py"
RAW = "raw.ingestao.pix"
MARKER = "bdp.pix.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    accounts = local.contas_cadastradas(local.CONTAS_DB)
    data = local.preparar(payloads, accounts)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_pix"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [8, 10, 3]:
        raise ValueError("volume diferente do lote Pix")

    tables, _ = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_pix", domain="pix")
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        contas=[dict(zip(local.CONTA_FIELDS, row, strict=True)) for row in accounts],
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_pix_references(client, plan):
    name = "silver.cadastro.conta"
    info = client.lookup("tables", name)
    if (not info or info.get("full_name") != name or info.get("owner") != client.user
            or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
        raise ValueError("metadados divergentes no cadastro de contas")
    rows = client.sql(f"SELECT id_conta, cd_produto, id_artefato FROM {name} ORDER BY id_conta")
    if rows != plan["contas"]:
        raise ValueError("referência de contas divergente")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_pix_references,
         publish_batch=publisher.publish_existing_tables)
