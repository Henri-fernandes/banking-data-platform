"""Carrega grupos, cotas, assembleias e contemplações em SQLite."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "consorcios.sqlite3"
FIXTURES = credito.ROOT / "fixtures/consorcios"
DDL = credito.ROOT / "sql/local/021_consorcios.sql"
APP_ID = 1111773276
FIELDS = {
    "grupo": ("id_grupo", "tp_bem", "dt_inicio"),
    "cota": ("id_cota", "id_grupo", "id_cliente", "dt_adesao"),
    "assembleia": ("id_assembleia", "id_grupo", "dt_assembleia"),
    "contemplacao": ("id_contemplacao", "id_cota", "id_assembleia", "tp_contemplacao"),
}


def clientes_cadastrados(database):
    with closing(credito.open_snapshot(database)) as db:
        return {
            cliente for cliente, in db.execute(
                "SELECT customer_id FROM silver_customer_geography WHERE release_id = ?",
                (credito.PUBLICACAO,),
            )
        }


def validar_contemplacao(row, registros):
    evento, cota, assembleia, _ = row
    if cota not in registros["cota"] or assembleia not in registros["assembleia"]:
        raise ValueError(f"cota ou assembleia ausente na contemplação: {evento}")
    _, grupo_cota, _, adesao = registros["cota"][cota]
    _, grupo_assembleia, data = registros["assembleia"][assembleia]
    if grupo_cota != grupo_assembleia or adesao > data:
        raise ValueError(f"grupo ou data incompatível na contemplação: {evento}")


def preparar(payloads, clientes):
    dados = {"raw_consorcios": []}
    registros = {}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.consorcios.{entidade}.v1", payload)
        dados["raw_consorcios"].append(bruto)
        bronze, silver, chaves = [], [], {}
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if any(campo.startswith("tp_") and not credito.IDENTIFICADOR.fullmatch(valor)
                   for campo, valor in zip(campos, row, strict=True)):
                raise ValueError(f"código de tipo inválido em {entidade}: {chave}")
            if entidade in ("cota", "assembleia"):
                grupo = row[1]
                if grupo not in registros["grupo"] or row[-1] < registros["grupo"][grupo][-1]:
                    raise ValueError(f"grupo ausente ou data anterior ao início em {entidade}: {chave}")
            if entidade == "cota" and row[2] not in clientes:
                raise ValueError(f"cliente ausente na cota: {chave}")
            if entidade == "contemplacao":
                validar_contemplacao(row, registros)

            chaves[chave] = row
            bronze.append((bruto[0], numero, *originais))
            publication = (credito.PUBLICACAO,) if entidade == "cota" else ()
            silver.append((*row, *publication, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
        registros[entidade] = chaves
    return dados


def carregar(database, payloads, clientes_db):
    if database.exists() and database.samefile(clientes_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, clientes_cadastrados(clientes_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_consorcios"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--clientes-db", type=Path, default=credito.CLIENTES_DB)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.clientes_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Consórcios: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
