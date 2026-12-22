"""Exporta as bases Gold e suas duas referências Silver para um ZIP local."""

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
SILVER_CONTRACTS = {
    "silver.credito.tipo_garantia": (("cd_tipo_garantia",), 3),
    "silver.mercado.operacao": (("id_operacao",), 16),
}


def write_object(db, archive, name, source, keys, volume):
    cursor = db.execute(f"SELECT * FROM {source} ORDER BY {', '.join(keys)}")
    columns = [column[0] for column in cursor.description]
    rows = cursor.fetchall()
    verify.check_grain(name, rows, keys, volume)
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(columns)
    writer.writerows(rows)
    payload = stream.getvalue().encode("utf-8")
    entry = name.replace(".", "/") + ".csv"
    archive.writestr(ZipInfo(entry), payload, compress_type=ZIP_DEFLATED)
    return {"objeto": name, "arquivo": entry, "linhas": len(rows), "sha256": verify.digest(payload)}


def export(artifacts, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"o arquivo de saída já existe: {output}")
    gold = verify.catalog_contract(verify.CATALOG.read_text(encoding="utf-8"))
    contracts = {**gold, **SILVER_CONTRACTS}
    sources = {**verify.OBJECTS, **verify.SILVER_REFERENCES}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".export-gold-", dir=output.parent) as tmp:
        staged = Path(tmp) / "dados.zip"
        with closing(sqlite3.connect(":memory:", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            verify.attach(db, artifacts)
            report = verify.check_snapshot(db, gold)
            with ZipFile(staged, "x") as archive:
                entries = [
                    write_object(db, archive, name, sources[name], keys, volume)
                    for name, (keys, volume) in contracts.items()
                ]
                manifest = {"versao": 1, "arquivos": entries, "validacao": report}
                archive.writestr(ZipInfo("manifesto.json"), json.dumps(manifest, indent=2) + "\n")
        # Publica no mesmo sistema de arquivos e falha se outra saída já ocupar o nome.
        os.link(staged, output)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=ARTIFACTS)
    parser.add_argument("--output", type=Path, default=ARTIFACTS / "gold-csv.zip")
    args = parser.parse_args(argv)
    try:
        manifest = export(args.artifacts, args.output)
    except (OSError, ValueError, KeyError, IndexError, csv.Error, sqlite3.Error) as exc:
        print(f"Exportação Gold: {exc}", file=sys.stderr)
        return 1
    files = manifest["arquivos"]
    print(f"{args.output}: {len(files)} CSVs e {sum(item['linhas'] for item in files)} linhas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
