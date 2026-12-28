"""Gera o notebook Serverless do lote de cartões de débito."""

import cartoes as local
import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main


OUTPUT = credito.ARTIFACTS / "databricks_cartoes_notebook.py"
RAW = "raw.ingestao.cartoes"
MARKER = "bdp.cartoes.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    refs = local.referencias(local.CONTAS_DB)
    data = local.preparar(payloads, refs)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_cartoes"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [3, 12, 5]:
        raise ValueError("volume diferente do lote de cartões")
    tables, _ = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_cartoes", domain="cartoes")
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        references={
            f"silver.cadastro.{name}": (fields, sorted(refs[name]))
            for name, fields in local.REFERENCES.items()
        },
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_cartao_references(client, plan):
    for name, (fields, rows) in plan["references"].items():
        info = client.lookup("tables", name)
        if (not info or info.get("full_name") != name or info.get("owner") != client.user
                or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
            raise ValueError(f"metadados de referência divergentes: {name}")
        columns = ", ".join(fields)
        actual = client.sql(f"SELECT {columns} FROM {name} ORDER BY {columns}")
        expected = [dict(zip(fields, row, strict=True)) for row in rows]
        if actual != expected:
            raise ValueError(f"referência de contas ou titulares divergente: {name}")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_cartao_references,
         publish_batch=publisher.publish_existing_tables)
