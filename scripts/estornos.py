"""Carrega os estornos de recebimento e seus motivos no SQLite local."""

import argparse
from contextlib import closing
import csv
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import sys

import credito
import credito_recebimento


DATABASE = credito.ARTIFACTS / "estornos.sqlite3"
FIXTURES = credito.ROOT / "fixtures/estornos"
DDL = credito.ROOT / "sql/local/017_estornos.sql"
APP_ID = 1111773272
FIELDS = {
    "motivo_estorno": ("cd_motivo", "nm_motivo"),
    "estorno": ("id_estorno", "id_recebimento", "cd_motivo", "dt_estorno", "vl_estorno", "cd_moeda"),
}


def referencia(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (credito_recebimento.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de recebimentos fora do contrato V1")
        return {
            receipt: (data, moeda, artefato) for receipt, data, moeda, artefato in db.execute(
                "SELECT id_recebimento, dt_recebimento, cd_moeda, id_artefato "
                "FROM silver_recebimento ORDER BY id_recebimento"
            )
        }


def validar_estorno(row, recebimentos, motivos):
    evento, recebimento, motivo, data, valor, moeda = row
    if recebimento not in recebimentos:
        raise ValueError(f"recebimento ausente: {recebimento}")
    if motivo not in motivos:
        raise ValueError(f"motivo de estorno desconhecido: {motivo}")
    data_original, moeda_original, _ = recebimentos[recebimento]
    if data < data_original or moeda != moeda_original or Decimal(valor) <= 0:
        raise ValueError(f"data, moeda ou magnitude incompatível: {evento}")


def preparar(payloads, recebimentos):
    dados = {"raw_estornos": []}
    motivos = set()
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.estornos.{entidade}.v1", payload)
        dados["raw_estornos"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            tipados = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, row, strict=True))
            if tipados[0] in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {tipados[0]}")
            if entidade == "estorno":
                validar_estorno(tipados, recebimentos, motivos)
            chaves.add(tipados[0])
            bronze.append((bruto[0], numero, *row))
            silver.append((*tipados, bruto[0], numero))
        if entidade == "motivo_estorno":
            motivos = chaves
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, recebimentos_db):
    recebimentos = referencia(recebimentos_db)
    if database.exists() and database.samefile(recebimentos_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, recebimentos)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_estornos"]),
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
        print(f"Estornos: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
