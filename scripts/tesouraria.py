"""Valida e carrega a base sintética local de tesouraria."""

import argparse
from contextlib import closing
import csv
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
import sqlite3
import sys

import credito
from produtos_calendario import calendario


DATABASE = credito.ARTIFACTS / "tesouraria.sqlite3"
FIXTURES = credito.ROOT / "fixtures/tesouraria"
DDL = credito.ROOT / "sql/local/010_tesouraria.sql"
APP_ID = 1111773266
FIELDS = {
    "instrumento": ("id_instrumento", "nm_instrumento", "cd_classe", "cd_moeda"),
    "carteira": ("id_carteira", "nm_carteira"),
    "operacao": ("id_operacao", "id_carteira", "id_instrumento", "dt_operacao", "cd_lado", "qt_operacao", "vl_preco", "cd_moeda"),
    "posicao": ("id_carteira", "id_instrumento", "dt_posicao", "qt_posicao"),
}
VIEWS = {"instrumento": "dm_instrumento", "carteira": "dm_carteira", "operacao": "ft_operacao", "posicao": "ft_posicao"}
DATES = ("2026-04-08", "2026-05-12", "2026-06-23")
FIXED_DECIMAL = re.compile(r"[+-]?[0-9]{1,12}(?:\.[0-9]{1,6})?")


def typed(field, value, days):
    if field.startswith(("qt_", "vl_")):
        if not FIXED_DECIMAL.fullmatch(value):
            raise ValueError(f"decimal fora do contrato: {field}")
        return format(Decimal(value) or Decimal(0), ".6f")
    if field.startswith("dt_"):
        if value not in days or value < "2026-04-01" or (field == "dt_posicao" and value not in DATES):
            raise ValueError(f"data fora do recorte: {field} {value}")
        return value
    if field == "cd_moeda":
        if value not in ("BRL", "USD"):
            raise ValueError("moeda fora do recorte")
        return value
    return credito.valor_tipado(field, value)


def preparar(payloads, referencia):
    with closing(sqlite3.connect(referencia.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        calendar = db.execute("SELECT * FROM dm_data ORDER BY dt_data").fetchall()
    if calendar != list(calendario(end=date(2026, 6, 30))):
        raise ValueError("calendário de origem fora do contrato")
    days = {row[0] for row in calendar}
    data = {"raw_tesouraria": []}
    for entity, fields in FIELDS.items():
        payload = payloads[entity]
        raw = credito.artefato(f"synthetic.tesouraria.{entity}.v1", payload)
        data["raw_tesouraria"].append(raw)
        bronze, silver = [], []
        for index, row in enumerate(credito.ler_registros(entity, payload, fields), 1):
            record = tuple(typed(field, value, days) for field, value in zip(fields, row, strict=True))
            bronze.append((raw[0], index, *row))
            silver.append((*record, raw[0], index))
        data[f"bronze_{entity}"] = bronze
        data[f"silver_{entity}"] = silver
    return data, calendar


def carregar(database, payloads, referencia):
    data, _ = preparar(payloads, referencia)
    mode = credito.gravar(database, data, DDL, APP_ID, VIEWS)
    return {"modo": mode, "artefatos": len(data["raw_tesouraria"]),
            **{view: len(data[f"silver_{entity}"]) for entity, view in VIEWS.items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--calendario-db", type=Path, default=credito.DATABASE)
    args = parser.parse_args(argv)
    try:
        paths = {name: args.fixtures / f"{name}_v1.csv" for name in FIELDS}
        inputs = (*paths.values(), args.calendario_db)
        if args.database.exists() and any(args.database.samefile(path) for path in inputs):
            raise ValueError("o banco de saída deve ser diferente das entradas")
        data = carregar(args.database, {name: path.read_bytes() for name, path in paths.items()}, args.calendario_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Tesouraria: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
