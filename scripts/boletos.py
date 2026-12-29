"""Carrega boletos, eventos e liquidações em SQLite."""

import argparse
from contextlib import closing
import csv
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import sys

import contas
import credito


DATABASE = credito.ARTIFACTS / "boletos.sqlite3"
CONTAS_DB = credito.ARTIFACTS / "contas.sqlite3"
FIXTURES = credito.ROOT / "fixtures/boletos"
DDL = credito.ROOT / "sql/local/023_boletos.sql"
APP_ID = 1111773278
CONTA_FIELDS = ("id_conta", "cd_produto", "id_artefato")
FIELDS = {
    "boleto": ("id_boleto", "id_cliente_pagador", "id_conta_beneficiaria", "dt_emissao",
               "dt_vencimento", "vl_nominal", "cd_moeda"),
    "evento_boleto": ("id_evento", "id_boleto", "dt_evento", "tp_evento"),
    "liquidacao": ("id_liquidacao", "id_boleto", "dt_pagamento", "dt_liquidacao", "vl_liquidado", "cd_moeda"),
}


def referencias(contas_db, clientes_db):
    with closing(sqlite3.connect(contas_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (contas.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("referência de contas fora do contrato V1")
        contas_ref = db.execute(f"SELECT {', '.join(CONTA_FIELDS)} FROM silver_conta ORDER BY id_conta").fetchall()
    with closing(credito.open_snapshot(clientes_db)) as db:
        clientes = {
            cliente for cliente, in db.execute(
                "SELECT customer_id FROM silver_customer_geography WHERE release_id = ?",
                (credito.PUBLICACAO,),
            )
        }
    return contas_ref, clientes


def validar_boleto(row, contas_ref, clientes):
    boleto, cliente, conta, emissao, vencimento, valor, _ = row
    if cliente not in clientes or conta not in contas_ref:
        raise ValueError(f"pagador ou conta beneficiária ausente: {boleto}")
    if vencimento < emissao or Decimal(valor) <= 0:
        raise ValueError(f"vencimento ou valor nominal incompatível: {boleto}")


def validar_vinculo(entidade, row, boletos):
    evento, boleto, data = row[:3]
    if boleto not in boletos:
        raise ValueError(f"boleto ausente em {entidade}: {evento}")
    emissao, moeda = boletos[boleto]
    if data < emissao:
        raise ValueError(f"data anterior à emissão em {entidade}: {evento}")
    if entidade == "liquidacao" and (row[3] < data or Decimal(row[4]) <= 0 or row[5] != moeda):
        raise ValueError(f"data, valor ou moeda incompatível na liquidação: {evento}")
    if entidade == "evento_boleto" and not credito.IDENTIFICADOR.fullmatch(row[3]):
        raise ValueError(f"código de tipo inválido no evento: {evento}")


def preparar(payloads, contas_ref, clientes):
    contas_validas = {conta for conta, _, _ in contas_ref}
    boletos = {}
    dados = {"raw_boletos": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.boletos.{entidade}.v1", payload)
        dados["raw_boletos"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if entidade == "boleto":
                validar_boleto(row, contas_validas, clientes)
                boletos[chave] = (row[3], row[6])
                row += (credito.PUBLICACAO,)
            else:
                validar_vinculo(entidade, row, boletos)
            chaves.add(chave)
            bronze.append((bruto[0], numero, *originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, contas_db, clientes_db):
    if database.exists() and any(database.samefile(path) for path in (contas_db, clientes_db)):
        raise ValueError("o banco de saída deve ser diferente das referências")
    dados = preparar(payloads, *referencias(contas_db, clientes_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_boletos"]),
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
        print(f"Boletos: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
