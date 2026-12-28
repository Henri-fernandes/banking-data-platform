"""Gera notebooks Serverless a partir dos planos de publicação."""

import argparse
from inspect import getsource
import json
from pathlib import Path
import re

from customer_geography import canonical, digest
import databricks_credito as publisher


class NotebookClient:
    def __init__(self, session):
        self.session = session
        self.user = self.sql("SELECT current_user() AS owner")[0]["owner"]

    def sql(self, statement, values=None):
        data = self.session.sql(statement, args=values)
        if statement.lstrip().upper().startswith("SELECT"):
            rows = data.limit(51).collect()
            if len(rows) > 50:
                raise ValueError("resultado acima do limite do plano")
            return [row.asDict() for row in rows]
        data.collect()
        return []

    def lookup(self, kind, name):
        if not re.fullmatch(r"[a-z][a-z0-9_.]*", name):
            raise ValueError("identificador de metadados inválido")
        if kind == "catalogs":
            info = dict(tuple(row) for row in self.session.sql(f"DESCRIBE CATALOG {name}").collect())
            return {"full_name": info["Catalog Name"], "owner": info["Owner"]}
        if kind == "schemas":
            catalog, schema = name.split(".")
            rows = self.sql(
                f"SELECT concat(catalog_name, '.', schema_name) AS full_name, schema_owner AS owner, comment "
                f"FROM {catalog}.information_schema.schemata WHERE schema_name = :schema",
                {"schema": schema},
            )
            row, = rows
            return row
        if kind != "tables":
            raise ValueError("tipo de metadados inválido")
        try:
            row, = self.session.sql(f"DESCRIBE TABLE EXTENDED {name} AS JSON").collect()
        except Exception as error:
            condition = getattr(error, "getCondition", None) or getattr(error, "getErrorClass", None)
            if condition is not None and condition() == "TABLE_OR_VIEW_NOT_FOUND":
                return None
            raise
        info = json.loads(row[0])
        columns = []
        for column in info["columns"]:
            kind = column["type"]["name"]
            type_name = "LONG" if kind == "bigint" else kind.upper()
            if kind == "decimal":
                kind = f"decimal({column['type']['precision']},{column['type']['scale']})"
            columns.append(dict(name=column["name"], type_name=type_name, type_text=kind,
                                nullable=column["nullable"]))
        return dict(full_name=".".join(info[key] for key in ("catalog_name", "schema_name", "table_name")),
                    owner=info["owner"], table_type=info["type"], data_source_format=info.get("provider", "").upper(),
                    columns=columns, properties=info.get("table_properties", {}),
                    view_definition=info.get("view_text"))


def notebook_source(plan, approved_hash=None, *, reference_check=None, publish_batch=publisher.publish):
    observed = digest(canonical({key: value for key, value in plan.items() if key != "plan_sha256"}).encode("utf-8"))
    if plan["plan_sha256"] != observed or (approved_hash is not None and approved_hash != observed):
        raise ValueError("o plano diverge do hash revisado")
    components = (canonical, publisher.normalize_view, publisher.check_namespace, publisher.verify_metadata,
                  publisher.verify_rows, publisher.check_calendar, publisher.check_references,
                  publisher.write_targets, publish_batch, NotebookClient)
    reference_arg = ""
    if reference_check is not None:
        components += (reference_check,)
        reference_arg = f", reference_check={reference_check.__name__}"
    definitions = "\n\n".join(getsource(component) for component in components)
    return (
        "# Databricks notebook source\nfrom hashlib import sha256\nimport json\nimport re\n"
        f"CALENDAR = {publisher.CALENDAR!r}\nMARKER = {publisher.MARKER!r}\n\n"
        + definitions
        + f"\n\nplan = {plan!r}\n"
        + "actual = sha256(canonical({k: v for k, v in plan.items() if k != 'plan_sha256'}).encode()).hexdigest()\n"
        + f"if actual != {observed!r}:\n    raise ValueError('plano de publicação divergente')\n"
        + "client = NotebookClient(spark)\nreport = {'writes': []}\n"
        + f"{publish_batch.__name__}(client, plan, report, read_only={approved_hash is None!r}{reference_arg})\n"
        + f"{publish_batch.__name__}(client, plan, {{'writes': []}}, read_only=True{reference_arg})\n"
        + "print(json.dumps({'plan_sha256': plan['plan_sha256'], 'writes': report['writes'], "
        + "'replay_read_only': True, 'rows': {k: len(v) for k, v in plan['expected'].items()}}))\n"
    )


def main(build_plan, output, description, *, reference_check=None, publish_batch=publisher.publish):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--expected-plan-sha256", help="hash revisado para habilitar as escritas no notebook")
    parser.add_argument("--output", type=Path, default=output)
    args = parser.parse_args()
    source = notebook_source(build_plan(), args.expected_plan_sha256,
                             reference_check=reference_check, publish_batch=publish_batch)
    compile(source, str(args.output), "exec")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(source)
    print(args.output.name)
