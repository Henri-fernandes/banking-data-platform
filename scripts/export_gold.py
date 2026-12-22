"""Exporta as bases Gold e referências Silver em CSV ou SQLite, com originação opcional."""

import argparse
from contextlib import closing
import csv
from io import StringIO
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import credito_originacao as originacao
import verify_gold as verify


ARTIFACTS = verify.ROOT / "artifacts"
OUTPUT_FILES = {"csv": "gold-csv.zip", "sqlite": "gold.sqlite3"}
SILVER_CONTRACTS = {
    "silver.credito.tipo_garantia": (("cd_tipo_garantia",), 3),
    "silver.mercado.operacao": (("id_operacao",), 16),
}
ORIGINACAO_CONTRACTS = {
    "silver.credito.proposta": (("id_proposta",), 12),
    "silver.credito.decisao": (("id_decisao",), 13),
    "silver.credito.proposta_contrato": (("id_contrato",), 6),
}
ORIGINACAO_SQL = verify.ROOT / "sql/local/012_originacao_consultas.sql"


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


def originacao_statements(sources):
    names = {f"silver_{entity}": sources[f"silver.credito.{entity}"] for entity in originacao.FIELDS}
    names["credito.ft_contrato"] = sources["gold.credito.ft_contrato"]
    sql = ORIGINACAO_SQL.read_text(encoding="utf-8")
    for statement in sql.split(";"):
        if statement.strip():
            yield re.sub(r"\b(?:silver_\w+|credito\.ft_contrato)\b", lambda match: names[match[0]], statement)


def write_sqlite(db, path, contracts, sources, *, with_originacao=False):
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
        original = list(verify.kit_statements(sql, sources))
        portable = list(verify.kit_statements(sql, tables))
        if with_originacao:
            original.extend(originacao_statements(sources))
            portable.extend(originacao_statements(tables))
        for origin_sql, local_sql in zip(original, portable, strict=True):
            if list(map(tuple, db.execute(origin_sql))) != target.execute(local_sql).fetchall():
                raise ValueError("resultado do kit no SQLite difere da origem")
        if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("falha na verificação de integridade do SQLite")
    return {"tabelas": {name: volume for name, (_, volume) in contracts.items()}}


def export(artifacts, output, file_format="csv", *, with_originacao=False):
    if with_originacao and file_format != "sqlite":
        raise ValueError("--with-originacao exige --format sqlite")
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"o arquivo de saída já existe: {output}")
    gold = verify.catalog_contract(verify.CATALOG.read_text(encoding="utf-8"))
    contracts = {**gold, **SILVER_CONTRACTS}
    sources = {**verify.OBJECTS, **verify.SILVER_REFERENCES}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".export-gold-", dir=output.parent) as tmp:
        staged = Path(tmp) / OUTPUT_FILES[file_format]
        if with_originacao:
            origin_db = Path(tmp) / "originacao.sqlite3"
            payloads = {name: (originacao.FIXTURES / f"{name}_v1.csv").read_bytes() for name in originacao.FIELDS}
            credito_db = artifacts / f"{verify.SNAPSHOTS['credito']}.sqlite3"
            clientes_db = artifacts / f"{verify.SNAPSHOTS['clientes']}.sqlite3"
            originacao.carregar(origin_db, payloads, credito_db, clientes_db)
            contracts.update(ORIGINACAO_CONTRACTS)
            sources.update({f"silver.credito.{name}": f"origem.silver_{name}" for name in originacao.FIELDS})
        with closing(sqlite3.connect(":memory:", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            if with_originacao:
                db.execute("ATTACH DATABASE ? AS origem", (origin_db.resolve().as_uri() + "?mode=ro",))
            verify.attach(db, artifacts)
            report = verify.check_snapshot(db, gold)
            if file_format == "sqlite":
                result = write_sqlite(db, staged, contracts, sources, with_originacao=with_originacao)
            else:
                result = write_zip(db, staged, contracts, sources, report)
        # Publica no mesmo sistema de arquivos e falha se outra saída já ocupar o nome.
        os.link(staged, output)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    parser.add_argument("--format", choices=OUTPUT_FILES, default="csv")
    parser.add_argument("--with-originacao", action="store_true", help="inclui a originação sintética no SQLite")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    filename = "gold-originacao.sqlite3" if args.with_originacao else OUTPUT_FILES[args.format]
    output = args.output or ARTIFACTS / filename
    try:
        result = export(args.artifacts, output, args.format, with_originacao=args.with_originacao)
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
