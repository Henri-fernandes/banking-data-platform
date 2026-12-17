"""Publica as referências do SGS validadas no snapshot local."""

from collections import defaultdict

from customer_geography import canonical, digest
from databricks_customer_fixture import merge_rows
from databricks_movimentos import MergePlan, check_namespace
import databricks_credito as common
import mercado


PLAN = mercado.credito.ARTIFACTS / "databricks_mercado_plan.json"
REPORT = mercado.credito.ARTIFACTS / "databricks_mercado_report.json"
RAW = "raw.ingestao.sgs"
MARKER = "bdp.mercado.version"
SCHEMAS = {f"{layer}.mercado": f"Banking Data Platform: mercado {layer}" for layer in ("bronze", "silver", "gold")}
LINEAGE = {"id_artefato": "STRING", "nr_registro": "LONG"}
SERIES = {**dict.fromkeys(mercado.CATALOG_FIELDS, "STRING"), "cd_serie": "LONG", **LINEAGE}
OBSERVATIONS = dict(cd_serie="LONG", dt_referencia="DATE", vl_observado="DECIMAL", **LINEAGE)
SHAPES = {
    RAW: ("raw_sgs", dict(id_artefato="STRING", cd_fonte="STRING", hash_sha256="STRING", qt_bytes="LONG",
                         conteudo="BINARY", url_origem="STRING", dt_captura="DATE"), ("id_artefato",)),
    "bronze.mercado.serie": ("bronze_serie", {**LINEAGE, **dict.fromkeys(mercado.CATALOG_FIELDS, "STRING")}, tuple(LINEAGE)),
    "bronze.mercado.observacao": ("bronze_observacao", dict(**LINEAGE, cd_serie="STRING", ds_data="STRING", ds_valor="STRING"), tuple(LINEAGE)),
    "silver.mercado.serie": ("silver_serie", SERIES, ("cd_serie",)),
    "silver.mercado.observacao": ("silver_observacao", OBSERVATIONS, ("cd_serie", "dt_referencia")),
    "gold.mercado.dm_serie": ("dm_serie", SERIES, ("cd_serie",)),
    "gold.mercado.ft_cambio": ("ft_cambio", OBSERVATIONS, ("cd_serie", "dt_referencia")),
    "gold.mercado.ft_juros": ("ft_juros", OBSERVATIONS, ("cd_serie", "dt_referencia")),
}
DDL_TYPES = {**common.TYPES, "DECIMAL": "DECIMAL(18,6)"}


def derivations():
    catalog_struct = ", ".join(f"{field} STRING" for field in mercado.CATALOG_FIELDS)
    catalog = ", ".join(f"p.col.{field} AS {field}" for field in mercado.CATALOG_FIELDS)
    series = ", ".join(mercado.CATALOG_FIELDS[1:])
    return {
        "bronze.mercado.serie": f"""
SELECT r.id_artefato, CAST(p.pos AS BIGINT) + 1 AS nr_registro, {catalog}
FROM {RAW} AS r,
LATERAL posexplode(from_json(decode(r.conteudo, 'UTF-8'), 'ARRAY<STRUCT<{catalog_struct}>>')) AS p
WHERE r.cd_fonte = 'catalogo.sgs.v1'
""".strip(),
        "bronze.mercado.observacao": f"""
SELECT r.id_artefato, CAST(p.pos AS BIGINT) + 1 AS nr_registro, substring(r.cd_fonte, 5) AS cd_serie,
       p.col.data AS ds_data, p.col.valor AS ds_valor
FROM {RAW} AS r,
LATERAL posexplode(from_json(decode(r.conteudo, 'UTF-8'), 'ARRAY<STRUCT<data STRING, valor STRING>>')) AS p
WHERE r.cd_fonte IN ('sgs.1', 'sgs.10813', 'sgs.11', 'sgs.432')
""".strip(),
        "silver.mercado.serie": f"""
SELECT CAST(cd_serie AS BIGINT) AS cd_serie, {series}, id_artefato, nr_registro
FROM bronze.mercado.serie
""".strip(),
        "silver.mercado.observacao": """
SELECT CAST(cd_serie AS BIGINT) AS cd_serie, to_date(ds_data, 'dd/MM/yyyy') AS dt_referencia,
       CAST(ds_valor AS DECIMAL(18,6)) AS vl_observado, id_artefato, nr_registro
FROM bronze.mercado.observacao
""".strip(),
    }


def view_sql():
    observations = ", ".join(f"o.{column}" for column in OBSERVATIONS)
    views = {"gold.mercado.dm_serie": f"SELECT {', '.join(SERIES)} FROM silver.mercado.serie"}
    for group, name in (("CAMBIO", "ft_cambio"), ("JUROS", "ft_juros")):
        views[f"gold.mercado.{name}"] = (
            f"SELECT {observations} FROM silver.mercado.observacao AS o "
            "JOIN silver.mercado.serie AS s ON o.cd_serie = s.cd_serie "
            f"WHERE s.cd_grupo = '{group}'"
        )
    return views


def merge_select(target, fields, keys, select):
    match = " AND ".join(f"t.{key} = s.{key}" for key in keys)
    return (f"MERGE INTO {target} AS t USING ({select}) AS s ON {match} "
            f"WHEN NOT MATCHED THEN INSERT ({', '.join(fields)}) VALUES ({', '.join('s.' + f for f in fields)})")


def serialize(value):
    return value.hex().upper() if isinstance(value, bytes) else str(value)


def groups(rows, fields):
    signatures = defaultdict(list)
    artifact = list(fields).index("id_artefato")
    for row in rows:
        encoded = ":".join(serialize(value).encode("utf-8").hex().upper() for value in row)
        signatures[row[artifact]].append(digest(encoded.encode("ascii")))
    return {
        key: {"id_artefato": key, "linhas": str(len(parts)), "hash": digest("".join(sorted(parts)).encode("ascii"))}
        for key, parts in signatures.items()
    }


def build_plan():
    tables, views, calendar = mercado.preparar(mercado.decode(mercado.CAPTURE.read_bytes()))
    all_data = {**tables, **views}
    common.verify_snapshot(all_data, mercado.DATABASE, mercado.DDL, mercado.APP_ID)
    ddl, expected, merges, view_selects = {}, {}, {}, view_sql()
    for name, (local, fields, keys) in SHAPES.items():
        expected[name] = groups(all_data[local], fields)
        if name in view_selects:
            ddl[name] = f"CREATE VIEW {name} AS {view_selects[name]}"
        else:
            typed = ", ".join(f"{field} {DDL_TYPES[kind]} NOT NULL" for field, kind in fields.items())
            ddl[name] = f"CREATE TABLE {name} ({typed}) USING DELTA TBLPROPERTIES ('{MARKER}' = '1')"
    for name, select in derivations().items():
        _, fields, keys = SHAPES[name]
        merges[name] = merge_select(name, fields, keys, select)
    raw = {}
    for row in tables["raw_sgs"]:
        recorder = MergePlan()
        values = dict(zip(SHAPES[RAW][1], map(serialize, row), strict=True))
        merge_rows(recorder, RAW, [values], {
            field: common.CASTS[kind] for field, kind in SHAPES[RAW][1].items() if kind != "STRING"
        }, ("id_artefato",))
        raw[row[0]], = recorder.steps
    plan = {
        "shapes": SHAPES, "marker": MARKER, "decimal_type": "decimal(18,6)", "schemas": SCHEMAS,
        "ddl": ddl, "views": view_selects, "merges": merges, "raw": raw, "signatures": expected,
        "calendar_before": common.calendar_signature(calendar[:90]), "calendar_after": common.calendar_signature(calendar),
        "counts": {name: len(all_data[local]) for name, (local, _, _) in SHAPES.items()},
    }
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def reconcile(client, plan, name):
    expressions = []
    for field, kind in SHAPES[name][1].items():
        value = f"hex({field})" if kind == "BINARY" else f"CAST({field} AS STRING)"
        expressions.append(f"coalesce(hex({value}), '!')")
    encoded = ", ".join(expressions)
    result = client.sql(f"""
        SELECT id_artefato, COUNT(*) AS linhas,
               sha2(concat_ws('', sort_array(collect_list(sha2(concat_ws(':', {encoded}), 256)))), 256) AS hash
        FROM {name} GROUP BY id_artefato
    """)
    expected = plan["signatures"][name]
    actual = {row["id_artefato"]: row for row in result}
    if len(actual) != len(result) or any(expected.get(key) != row for key, row in actual.items()):
        raise ValueError(f"conteúdo divergente em {name}")
    missing = expected.keys() - actual.keys()
    if name != RAW and actual and missing:
        raise ValueError(f"lote parcial fora do contrato em {name}")
    return missing


def publish(client, plan, report, *, read_only=False):
    for catalog in ("raw", "bronze", "silver", "gold"):
        if not check_namespace(client, "catalogs", catalog):
            raise ValueError(f"catálogo ausente: {catalog}")
    if not check_namespace(client, "schemas", "raw.ingestao") or not common.check_calendar(client, plan):
        raise ValueError("namespace RAW ou calendário de 181 dias não confirmado")
    schemas = {name: check_namespace(client, "schemas", name, comment) for name, comment in SCHEMAS.items()}
    present = {name: schemas.get(name.rsplit(".", 1)[0], True) and common.verify_metadata(client, plan, name)
               for name in SHAPES}
    missing = {name: reconcile(client, plan, name) if present[name] else plan["signatures"][name].keys()
               for name in SHAPES}
    if any(present[name] for name in plan["views"]) and any(missing[name] for name in SHAPES if name not in plan["views"]):
        raise ValueError("view existente com tabelas de origem incompletas")
    if read_only:
        if any(missing.values()):
            raise ValueError("releitura exige lote completo")
        return

    def change(name, statement, values=None):
        client.sql(statement, values)
        report["writes"].append(name)
        print(name, flush=True)

    for name, exists in schemas.items():
        if not exists:
            change(name, f"CREATE SCHEMA {name} COMMENT '{SCHEMAS[name]}'")
            if not check_namespace(client, "schemas", name, SCHEMAS[name]):
                raise ValueError(f"schema não confirmado: {name}")
    for name in SHAPES:
        if not missing[name]:
            continue
        if not present[name]:
            change(name, plan["ddl"][name])
            if not common.verify_metadata(client, plan, name):
                raise ValueError(f"criação não confirmada: {name}")
        if name == RAW:
            for key in sorted(missing[name]):
                step = plan["raw"][key]
                change(name + " (captura)", step["statement"], step["parameters"])
        elif name in plan["merges"]:
            change(name + " (carga)", plan["merges"][name])
        if reconcile(client, plan, name):
            raise ValueError(f"publicação incompleta: {name}")


if __name__ == "__main__":
    raise SystemExit(common.run(build_plan, PLAN, REPORT, __doc__, publish_batch=publish))
