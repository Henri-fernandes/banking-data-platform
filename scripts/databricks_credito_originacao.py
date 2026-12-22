"""Prepara o plano Databricks para o lote de originação de crédito."""

from collections import Counter
from functools import partial

import credito
import credito_originacao as local
from customer_geography import canonical, digest
import databricks_credito as publisher


PLAN = credito.ARTIFACTS / "databricks_credito_originacao_plan.json"
REPORT = credito.ARTIFACTS / "databricks_credito_originacao_report.json"
RAW = "raw.ingestao.credito_originacao"
MARKER = "bdp.credito.originacao.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, credito.DATABASE, credito.CLIENTES_DB)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    propostas, decisoes, vinculos = (data[f"silver_{name}"] for name in local.FIELDS)
    decision_counts = Counter(row[1] for row in decisoes)
    if (list(map(len, (propostas, decisoes, vinculos))) != [12, 13, 6]
            or len(data["raw_credito_originacao"]) != 3
            or sorted(decision_counts.values()) != [1] * 9 + [2] * 2
            or len({row[1] for row in vinculos}) != 6):
        raise ValueError("volume ou cardinalidade diferente do lote aprovado")

    tables, views = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local="raw_credito_originacao")
    plan = publisher.plan_objects(data, tables, views, {}, MARKER)
    base = publisher.build_plan()
    refs = ("gold.credito.dm_modalidade", "gold.credito.ft_contrato")
    plan.update(
        marker=MARKER, require_existing=True,
        schemas={name: publisher.SCHEMAS[name] for name in ("bronze.credito", "silver.credito")},
        clients=sorted({row[1] for row in propostas}), publication=credito.PUBLICACAO,
        **{key: base[key] for key in ("calendar_before", "calendar_after")},
        base={key: {target: base[key][target] for target in refs} for key in ("shapes", "expected", "views")},
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_references(client, plan):
    publisher.check_references(client, plan)
    publisher.check_references(client, {key: plan[key] for key in ("clients", "publication")})


if __name__ == "__main__":
    raise SystemExit(publisher.run(
        build_plan, PLAN, REPORT, __doc__, publish_batch=partial(publisher.publish, reference_check=check_references),
    ))
