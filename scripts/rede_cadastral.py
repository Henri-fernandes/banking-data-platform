"""Carrega regionais, filiais e vínculos de contas no SQLite local."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import contas
import credito


DATABASE = credito.ARTIFACTS / "rede_cadastral.sqlite3"
CONTAS_DB = credito.ARTIFACTS / "contas.sqlite3"
FIXTURES = credito.ROOT / "fixtures/rede_cadastral"
DDL = credito.ROOT / "sql/local/014_rede_cadastral.sql"
APP_ID = 1111773269
FIELDS = {
    "regional": ("cd_regional", "nm_regional"),
    "filial": ("cd_filial", "nm_filial", "cd_regional", "sg_uf"),
    "conta_filial": ("id_conta", "cd_filial"),
}


def referencias(contas_db, clientes_db):
    with closing(sqlite3.connect(contas_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (contas.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de contas fora do contrato V1")
        contas_validas = {codigo for codigo, in db.execute("SELECT id_conta FROM silver_conta")}
    with closing(credito.open_snapshot(clientes_db)) as db:
        ufs = {uf for uf, in db.execute("""
            SELECT s.state_code FROM dataset_release AS r
            JOIN bronze_state_reference AS s ON s.artifact_id = r.state_artifact_id
            WHERE r.release_id = ? AND r.reference_date = '2026-03-31' AND r.revision = 1
        """, (credito.PUBLICACAO,))}
    if len(ufs) != 27:
        raise ValueError("referência de UFs fora da publicação cadastrada")
    return {"id_conta": contas_validas, "sg_uf": ufs}


def preparar(payloads, contas_db, clientes_db):
    refs = referencias(contas_db, clientes_db)
    dados = {"raw_rede": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.rede.{entidade}.v1", payload)
        dados["raw_rede"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            for campo, valor in zip(campos, row, strict=True):
                credito.valor_tipado(campo, valor)
                if campo in refs and valor not in refs[campo]:
                    raise ValueError(f"referência ausente em {entidade}, registro {numero}: {campo}")
            if row[0] in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {row[0]}")
            chaves.add(row[0])
            bronze.append((bruto[0], numero, *row))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
        refs[campos[0]] = chaves
    return dados


def carregar(database, payloads, contas_db, clientes_db):
    if database.exists() and any(database.samefile(path) for path in (contas_db, clientes_db)):
        raise ValueError("o banco de saída deve ser diferente das referências")
    dados = preparar(payloads, contas_db, clientes_db)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_rede"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--contas-db", type=Path, default=CONTAS_DB)
    parser.add_argument("--clientes-db", type=Path, default=credito.CLIENTES_DB)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.contas_db, args.clientes_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Rede cadastral: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
