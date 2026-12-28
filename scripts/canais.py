"""Carrega canais e vínculos com movimentos e propostas no SQLite local."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import credito
import credito_originacao as originacao
import movimentos


DATABASE = credito.ARTIFACTS / "canais.sqlite3"
FIXTURES = credito.ROOT / "fixtures/canais"
DDL = credito.ROOT / "sql/local/015_canais.sql"
APP_ID = 1111773270
FIELDS = {
    "canal": ("cd_canal", "nm_canal"),
    "movimento_canal": ("id_movimento", "cd_canal"),
    "proposta_canal": ("id_proposta", "cd_canal"),
}
REFERENCES = {
    "id_movimento": ("ft_movimento", movimentos.APP_ID),
    "id_proposta": ("silver_proposta", originacao.APP_ID),
}


def referencia(path, key):
    table, app_id = REFERENCES[key]
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (app_id,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError(f"referência fora do contrato V1: {table}")
        return dict(db.execute(f"SELECT {key}, id_artefato FROM {table} ORDER BY {key}"))


def preparar(payloads, movimentos_db, propostas_db):
    refs = {"id_movimento": referencia(movimentos_db, "id_movimento"),
            "id_proposta": referencia(propostas_db, "id_proposta")}
    dados = {"raw_canais": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.canais.{entidade}.v1", payload)
        dados["raw_canais"].append(bruto)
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
        if campos[0] in refs and chaves != refs[campos[0]].keys():
            raise ValueError(f"cobertura incompleta em {entidade}")
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
        if entidade == "canal":
            refs["cd_canal"] = chaves
    return dados


def carregar(database, payloads, movimentos_db, propostas_db):
    if database.exists() and any(database.samefile(path) for path in (movimentos_db, propostas_db)):
        raise ValueError("o banco de saída deve ser diferente das referências")
    dados = preparar(payloads, movimentos_db, propostas_db)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_canais"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--movimentos-db", type=Path, default=movimentos.DATABASE)
    parser.add_argument("--propostas-db", type=Path, default=originacao.DATABASE)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.movimentos_db, args.propostas_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Canais: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
