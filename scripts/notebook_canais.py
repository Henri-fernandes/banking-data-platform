"""Gera o notebook Serverless do lote de canais de atendimento."""

import canais as local
import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main


OUTPUT = credito.ARTIFACTS / "databricks_canais_notebook.py"
RAW = "raw.ingestao.canais"
MARKER = "bdp.canais.version"
DOMAINS = {"canal": "cadastro", "movimento_canal": "contas", "proposta_canal": "credito"}


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, local.movimentos.DATABASE, local.originacao.DATABASE)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_canais"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [4, 12, 12]:
        raise ValueError("volume diferente do lote de canais")

    tables = {}
    for name, domain in DOMAINS.items():
        layout, _ = publisher.layout({name: local.FIELDS[name]}, {}, raw=RAW, raw_local="raw_canais", domain=domain)
        tables.update(layout)
    plan = publisher.plan_objects(data, tables, {}, {}, MARKER)
    plan.update(
        marker=MARKER,
        schemas=dict.fromkeys(target.rsplit(".", 1)[0] for target in tables),
        references={
            "silver.contas.movimento": ("id_movimento", local.referencia(local.movimentos.DATABASE, "id_movimento")),
            "silver.credito.proposta": ("id_proposta", local.referencia(local.originacao.DATABASE, "id_proposta")),
        },
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_canais_references(client, plan):
    for name, (key, expected) in plan["references"].items():
        info = client.lookup("tables", name)
        if (not info or info.get("full_name") != name or info.get("owner") != client.user
                or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
            raise ValueError(f"metadados de referência divergentes: {name}")
        rows = client.sql(f"SELECT {key}, id_artefato FROM {name} ORDER BY {key}")
        if rows != [{key: value, "id_artefato": artifact} for value, artifact in sorted(expected.items())]:
            raise ValueError(f"eventos de referência divergentes: {name}")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_canais_references,
         publish_batch=publisher.publish_existing_tables)
