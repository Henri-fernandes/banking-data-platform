"""Gera o notebook Serverless do lote de débito automático."""

import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main
import debito_automatico as local


OUTPUT = credito.ARTIFACTS / "databricks_debito_automatico_notebook.py"
RAW = "raw.ingestao.debito_automatico"
MARKER = "bdp.debito_automatico.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    titulares = local.titulares_cadastrados(local.CONTAS_DB)
    data = local.preparar(payloads, titulares)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_debito_automatico"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [4, 8, 10]:
        raise ValueError("volume diferente do lote de débito automático")
    tables, _ = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_debito_automatico", domain="debito_automatico")
    target = "silver.debito_automatico.autorizacao"
    name, _, keys = tables[target]
    fields = {field: publisher.silver_type(field) for field in local.FIELDS["autorizacao"]}
    tables[target] = (name, {**fields, "id_publicacao_cliente": "STRING", **publisher.LINEAGE}, keys)
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        titulares=[dict(zip(local.TITULAR_FIELDS, row, strict=True)) for row in titulares],
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_debito_references(client, plan):
    name = "silver.cadastro.conta_titular"
    info = client.lookup("tables", name)
    if (not info or info.get("full_name") != name or info.get("owner") != client.user
            or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
        raise ValueError("metadados divergentes no cadastro de titularidade")
    rows = client.sql(f"""
        SELECT id_conta, id_cliente, id_publicacao_cliente, id_artefato
        FROM {name} ORDER BY id_conta, id_cliente
    """)
    if rows != plan["titulares"]:
        raise ValueError("referência de titularidade divergente")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_debito_references,
         publish_batch=publisher.publish_existing_tables)
