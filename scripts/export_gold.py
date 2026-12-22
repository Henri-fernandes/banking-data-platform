"""Exporta as bases Gold e suas duas referências Silver em CSV ou SQLite."""

import argparse
from contextlib import closing
import csv
from io import StringIO
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import verify_gold as verify


ARTIFACTS = verify.ROOT / "artifacts"
OUTPUT_FILES = {"csv": "gold-csv.zip", "sqlite": "gold.sqlite3"}
SILVER_CONTRACTS = {
    "silver.credito.tipo_garantia": (("cd_tipo_garantia",), 3),
    "silver.mercado.operacao": (("id_operacao",), 16),
}


def read_object(db, name, source, keys, volume):
    cursor = db.execute(f"SELECT * FROM {source} ORDER BY {', '.join(keys)}")
    columns = [column[0] for column in cursor.description]
    rows = cursor.fetchall()
    verify.check_grain(name, rows, keys, volume)
    return columns, rows


def write_object(db, archive, name, source, keys, volume):
    columns, rows = read_object(db, name, source, keys, volume)
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(columns)
    writer.writerows(rows)
    payload = stream.getvalue().encode("utf-8")
    entry = name.replace(".", "/") + ".csv"
    archive.writestr(ZipInfo(entry), payload, compress_type=ZIP_DEFLATED)
    return {"objeto": name, "arquivo": entry, "linhas": len(rows), "sha256": verify.digest(payload)}


def write_zip(db, path, contracts, sources, report):
    with ZipFile(path, "x") as archive:
        entries = [
            write_object(db, archive, name, sources[name], keys, volume)
            for name, (keys, volume) in contracts.items()
        ]
        manifest = {"versao": 1, "arquivos": entries, "validacao": report}
        archive.writestr(ZipInfo("manifesto.json"), json.dumps(manifest, indent=2) + "\n")
    return manifest


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def write_sqlite(db, path, contracts, sources):
    tables = {name: quote(name) for name in contracts}
    with closing(sqlite3.connect(path)) as target, target:
        target.execute("BEGIN")
        for name, (keys, volume) in contracts.items():
            columns, rows = read_object(db, name, sources[name], keys, volume)
            fields = ", ".join(f"{quote(column)} ANY" for column in columns)
            key = ", ".join(map(quote, keys))
            table = tables[name]
            target.execute(f"CREATE TABLE {table} ({fields}, PRIMARY KEY ({key})) STRICT")
            placeholders = ", ".join("?" for _ in columns)
            target.executemany(f"INSERT INTO {table} VALUES ({placeholders})", rows)
            copied = target.execute(f"SELECT * FROM {table} ORDER BY {key}").fetchall()
            if copied != list(map(tuple, rows)):
                raise ValueError(f"{name}: conteúdo do SQLite difere da origem")
        sql = verify.KIT.read_text(encoding="utf-8")
        original = verify.kit_statements(sql, sources)
        portable = verify.kit_statements(sql, tables)
        for origin_sql, local_sql in zip(original, portable, strict=True):
            if list(map(tuple, db.execute(origin_sql))) != target.execute(local_sql).fetchall():
                raise ValueError("resultado do kit no SQLite difere da origem")
        if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("falha na verificação de integridade do SQLite")
    return {"tabelas": {name: volume for name, (_, volume) in contracts.items()}}


def export(artifacts, output, file_format="csv"):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"o arquivo de saída já existe: {output}")
    gold = verify.catalog_contract(verify.CATALOG.read_text(encoding="utf-8"))
    contracts = {**gold, **SILVER_CONTRACTS}
    sources = {**verify.OBJECTS, **verify.SILVER_REFERENCES}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".export-gold-", dir=output.parent) as tmp:
        staged = Path(tmp) / OUTPUT_FILES[file_format]
        with closing(sqlite3.connect(":memory:", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            verify.attach(db, artifacts)
            report = verify.check_snapshot(db, gold)
            if file_format == "sqlite":
                result = write_sqlite(db, staged, contracts, sources)
            else:
                result = write_zip(db, staged, contracts, sources, report)
        # Publica no mesmo sistema de arquivos e falha se outra saída já ocupar o nome.
        os.link(staged, output)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    parser.add_argument("--format", choices=OUTPUT_FILES, default="csv")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    output = args.output or ARTIFACTS / OUTPUT_FILES[args.format]
    try:
        result = export(args.artifacts, output, args.format)
    except (OSError, ValueError, KeyError, IndexError, csv.Error, sqlite3.Error) as exc:
        print(f"Exportação Gold: {exc}", file=sys.stderr)
        return 1
    if args.format == "sqlite":
        tables = result["tabelas"]
        print(f"{output}: {len(tables)} tabelas e {sum(tables.values())} linhas")
    else:
        files = result["arquivos"]
        print(f"{output}: {len(files)} CSVs e {sum(item['linhas'] for item in files)} linhas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
