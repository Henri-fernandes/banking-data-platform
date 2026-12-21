"""Prepara e publica as quatro bases sintéticas de tesouraria."""

from collections import Counter
from functools import partial

import credito
from customer_geography import canonical, digest
import databricks_credito as common
import databricks_mercado as mercado
import tesouraria as local


PLAN = credito.ARTIFACTS / "databricks_tesouraria_plan.json"
REPORT = credito.ARTIFACTS / "databricks_tesouraria_report.json"
MARKER = "bdp.tesouraria.version"
PUBLISHED_VIEWS = {entity: view for entity, view in local.VIEWS.items() if entity != "operacao"}


def field_type(field):
    return "DECIMAL" if field.startswith("qt_") else common.silver_type(field)


def build_plan():
    payloads = {entity: (local.FIXTURES / f"{entity}_v1.csv").read_bytes() for entity in local.FIELDS}
    data, calendar = local.preparar(payloads, credito.DATABASE)
    views = {view: data[f"silver_{entity}"] for entity, view in local.VIEWS.items()}
    common.verify_snapshot({**data, **views}, local.DATABASE, local.DDL, local.APP_ID)
    operations = Counter(row[1:4] for row in views["ft_operacao"])
    positions = Counter(row[:2] for row in views["ft_posicao"])
    if ([len(rows) for rows in views.values()] != [4, 2, 16, 10]
            or sorted({row[2] for row in views["ft_posicao"]}) != list(local.DATES)
            or max(operations.values()) < 2 or max(positions.values()) < 2):
        raise ValueError("volume ou cardinalidade diferente do lote aprovado")
    tables, targets = common.layout(
        local.FIELDS, PUBLISHED_VIEWS, raw="raw.ingestao.tesouraria", raw_local="raw_tesouraria",
        domain="mercado", keys_by_entity={"posicao": ("id_carteira", "id_instrumento", "dt_posicao")},
        field_type=field_type,
    )
    plan = common.plan_objects({**data, **views}, tables, targets, PUBLISHED_VIEWS, MARKER, decimal="DECIMAL(18,6)")
    plan.update(
        marker=MARKER, decimal_type="decimal(18,6)", schemas=mercado.SCHEMAS, require_existing=True,
        calendar_before=common.calendar_signature(calendar[:90]),
        calendar_after=common.calendar_signature(calendar), position_dates=list(local.DATES),
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_market(client, plan):
    dates = {f"date{i}": value for i, value in enumerate(plan["position_dates"])}
    params = ", ".join(f":{key}" for key in dates)
    result = client.sql(
        "SELECT CAST(dt_referencia AS STRING) AS dt_referencia, cd_serie FROM gold.mercado.ft_cambio "
        f"WHERE CAST(dt_referencia AS STRING) IN ({params}) AND cd_serie IN (1, 10813) "
        "ORDER BY dt_referencia, cd_serie",
        dates,
    )
    expected = [{"dt_referencia": day, "cd_serie": series}
                for day in plan["position_dates"] for series in ("1", "10813")]
    if result != expected:
        raise ValueError("cotações de referência não conferem com as datas propostas")


if __name__ == "__main__":
    raise SystemExit(common.run(
        build_plan, PLAN, REPORT, __doc__, publish_batch=partial(common.publish, reference_check=check_market),
    ))
