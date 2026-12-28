"""Gera o notebook Serverless do lote de regionais e filiais."""

from contextlib import closing
import sqlite3

import credito
from customer_geography import canonical, digest
import databricks_credito as publisher
from databricks_notebook import main
import rede_cadastral as local


OUTPUT = credito.ARTIFACTS / "databricks_rede_cadastral_notebook.py"
RAW = "raw.ingestao.rede"
MARKER = "bdp.rede.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, local.CONTAS_DB, credito.CLIENTES_DB)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    if len(data["raw_rede"]) != 3 or [len(data[f"silver_{name}"]) for name in local.FIELDS] != [3, 4, 3]:
        raise ValueError("volume diferente do lote cadastral")
    with closing(sqlite3.connect(local.CONTAS_DB.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        contas = [dict(id_conta=key, id_artefato=artifact) for key, artifact in db.execute(
            "SELECT id_conta, id_artefato FROM silver_conta ORDER BY id_conta"
        )]
    with closing(credito.open_snapshot(credito.CLIENTES_DB)) as db:
        ufs = [dict(cd_uf=str(code), sg_uf=sigla, id_artefato_uf=artifact) for code, sigla, artifact in db.execute("""
            SELECT s.state_id, s.state_code, s.artifact_id FROM dataset_release r
            JOIN bronze_state_reference s ON s.artifact_id = r.state_artifact_id
            WHERE r.release_id = ? ORDER BY s.state_code
        """, (credito.PUBLICACAO,))]
    tables, views = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_rede", domain="cadastro")
    plan = publisher.plan_objects(data, tables, views, {}, MARKER)
    plan.update(marker=MARKER, schemas=dict.fromkeys(("raw.ingestao", "bronze.cadastro", "silver.cadastro")),
                publication=credito.PUBLICACAO, contas=contas, ufs=ufs)
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_rede_references(client, plan):
    for name in ("silver.cadastro.conta", "silver.controle.publicacao", "bronze.referencia.uf"):
        info = client.lookup("tables", name)
        if (not info or info.get("full_name") != name or info.get("owner") != client.user
                or info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"):
            raise ValueError(f"metadados de referência divergentes: {name}")
    accounts = client.sql("SELECT id_conta, id_artefato FROM silver.cadastro.conta ORDER BY id_conta")
    if accounts != plan["contas"]:
        raise ValueError("contas de referência divergentes")
    states = client.sql("""
        SELECT CAST(s.cd_uf AS STRING) AS cd_uf, s.sg_uf, s.id_artefato AS id_artefato_uf
        FROM silver.controle.publicacao r JOIN bronze.referencia.uf s ON r.id_artefato_uf = s.id_artefato
        WHERE r.id_publicacao = :pub AND r.dt_referencia = DATE '2026-03-31' AND r.nr_revisao = 1
        ORDER BY s.sg_uf
    """, {"pub": plan["publication"]})
    if states != plan["ufs"]:
        raise ValueError("UFs divergentes da publicação de referência")


if __name__ == "__main__":
    main(build_plan, OUTPUT, __doc__, reference_check=check_rede_references,
         publish_batch=publisher.publish_existing_tables)
