"""Prepara e publica o lote de garantias, renegociações e cobrança."""

from collections import Counter

import credito
import credito_eventos as local
from customer_geography import canonical, digest
import databricks_credito as publisher


PLAN = credito.ARTIFACTS / "databricks_credito_eventos_plan.json"
REPORT = credito.ARTIFACTS / "databricks_credito_eventos_report.json"
RAW = "raw.ingestao.credito_evento"
MARKER = "bdp.credito.evento.version"
PUBLISHED_VIEWS = {entity: view for entity, view in local.VIEWS.items() if entity != "tipo_garantia"}


def build_plan():
    payloads = {name: (local.FIXTURES / f"{name}_v1.csv").read_bytes() for name in local.FIELDS}
    data = local.preparar(payloads, credito.DATABASE)
    data.update({view: data[f"silver_{entity}"] for entity, view in local.VIEWS.items()})
    publisher.verify_snapshot(data, local.DATABASE, local.DDL, local.APP_ID)
    tables, views = publisher.layout(local.FIELDS, PUBLISHED_VIEWS, raw=RAW, raw_local="raw_credito_evento")
    plan = publisher.plan_objects(data, tables, views, PUBLISHED_VIEWS, MARKER)
    base = publisher.build_plan()
    refs = ("gold.credito.ft_contrato", "gold.credito.ft_parcela")
    warranties = Counter(row[1] for row in data["ft_garantia"])
    contracts = {row["id_contrato"] for row in base["expected"][refs[0]]}
    renegotiations = Counter(row[1] for row in data["ft_renegociacao"])
    collection_actions = Counter(row[1:3] for row in data["ft_cobranca"])
    if ([len(data[view]) for view in local.VIEWS.values()] != [3, 6, 4, 12]
            or len(data["raw_credito_evento"]) != 4 or not contracts.difference(warranties)
            or max(warranties.values()) < 2 or max(renegotiations.values()) < 2
            or max(collection_actions.values()) < 2):
        raise ValueError("volume ou cardinalidade diferente do lote aprovado")
    plan.update(
        marker=MARKER, schemas=publisher.SCHEMAS,
        **{key: base[key] for key in ("calendar_before", "calendar_after")},
        base={key: {target: base[key][target] for target in refs} for key in ("shapes", "expected", "views")},
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


if __name__ == "__main__":
    raise SystemExit(publisher.run(build_plan, PLAN, REPORT, __doc__))
