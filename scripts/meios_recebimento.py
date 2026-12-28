"""Carrega os meios dos recebimentos de crédito no SQLite local."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import credito
import credito_recebimento


DATABASE = credito.ARTIFACTS / "meios_recebimento.sqlite3"
FIXTURES = credito.ROOT / "fixtures/meios_recebimento"
DDL = credito.ROOT / "sql/local/016_meios_recebimento.sql"
APP_ID = 1111773271
FIELDS = {
    "meio_pagamento": ("cd_meio", "nm_meio"),
    "recebimento_meio": ("id_recebimento", "cd_meio"),
}


def referencia(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (credito_recebimento.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de recebimentos fora do contrato V1")
        return dict(db.execute(
            "SELECT id_recebimento, id_artefato FROM silver_recebimento ORDER BY id_recebimento"
        ))


def preparar(payloads, recebimentos):
    dados = {"raw_meios": []}
    chaves = {}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.meios.{entidade}.v1", payload)
        dados["raw_meios"].append(bruto)
        bronze, silver, encontrados = [], [], set()
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            for campo, valor in zip(campos, row, strict=True):
                credito.valor_tipado(campo, valor)
            if row[0] in encontrados:
                raise ValueError(f"chave duplicada em {entidade}: {row[0]}")
            if entidade == "recebimento_meio":
                if row[0] not in recebimentos:
                    raise ValueError(f"recebimento ausente: {row[0]}")
                if row[1] not in chaves["meio_pagamento"]:
                    raise ValueError(f"meio de pagamento desconhecido: {row[1]}")
            encontrados.add(row[0])
            bronze.append((bruto[0], numero, *row))
            silver.append((*row, bruto[0], numero))
        chaves[entidade] = encontrados
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    if chaves["recebimento_meio"] != recebimentos.keys():
        raise ValueError("cobertura incompleta dos recebimentos")
    return dados


def carregar(database, payloads, recebimentos_db):
    recebimentos = referencia(recebimentos_db)
    if database.exists() and database.samefile(recebimentos_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, recebimentos)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_meios"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--recebimentos-db", type=Path, default=credito_recebimento.DATABASE)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.recebimentos_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Meios de recebimento: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
