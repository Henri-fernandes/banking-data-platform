"""Prepara o plano Databricks para recebimentos e alocações de crédito."""

from collections import Counter

import credito
import credito_recebimento as local
from customer_geography import canonical, digest
import databricks_credito as publisher


PLAN = credito.ARTIFACTS / "databricks_credito_recebimento_plan.json"
REPORT = credito.ARTIFACTS / "databricks_credito_recebimento_report.json"
RAW = "raw.ingestao.credito_recebimento"
RAW_LOCAL = "raw_credito_recebimento"
MARKER = "bdp.credito.recebimento.version"


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, credito.DATABASE)
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    allocations = Counter(row[1] for row in data["silver_alocacao"])
    if (len(data[RAW_LOCAL]) != 2 or len(data["silver_recebimento"]) != 10
            or sorted(allocations.values()) != [1] * 8 + [2] * 2):
        raise ValueError("volume ou cardinalidade diferente do lote aprovado")

    tables, views = publisher.layout(local.FIELDS, {}, raw=RAW, raw_local=RAW_LOCAL)
    plan = publisher.plan_objects(data, tables, views, {}, MARKER)
    base = publisher.build_plan()
    refs = ("gold.credito.ft_contrato", "gold.credito.ft_parcela", "gold.credito.ft_pagamento")
    plan.update(
        marker=MARKER,
        schemas={name: publisher.SCHEMAS[name] for name in ("bronze.credito", "silver.credito")},
        **{key: base[key] for key in ("calendar_before", "calendar_after")},
        base={key: {target: base[key][target] for target in refs} for key in ("shapes", "expected", "views")},
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


if __name__ == "__main__":
    raise SystemExit(publisher.run(build_plan, PLAN, REPORT, __doc__))
