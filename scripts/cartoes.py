"""Carrega cartões de débito, transações e eventos em SQLite."""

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

import contas
import credito


DATABASE = credito.ARTIFACTS / "cartoes.sqlite3"
CONTAS_DB = credito.ARTIFACTS / "contas.sqlite3"
FIXTURES = credito.ROOT / "fixtures/cartoes"
DDL = credito.ROOT / "sql/local/018_cartoes.sql"
APP_ID = 1111773273
FIELDS = {
    "cartao": ("id_cartao", "id_conta", "id_cliente", "dt_emissao"),
    "transacao": ("id_transacao", "id_cartao", "dt_transacao", "vl_transacao", "cd_moeda"),
    "evento_cartao": ("id_evento", "id_cartao", "dt_evento", "tp_evento"),
}
REFERENCES = {
    "conta": ("id_conta", "cd_produto", "id_artefato"),
    "conta_titular": ("id_conta", "id_cliente", "id_publicacao_cliente", "id_artefato"),
}
EVENTOS = frozenset({"BLOQUEIO", "DESBLOQUEIO", "CANCELAMENTO"})


def referencias(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (contas.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("referência de contas fora do contrato V1")
        return {
            name: db.execute(f"SELECT {', '.join(fields)} FROM silver_{name}").fetchall()
            for name, fields in REFERENCES.items()
        }


def valor_tipado(campo, valor):
    if campo.startswith("dt_"):
        data = date.fromisoformat(valor)
        if data.isoformat() != valor or (data.year, data.month) != (2026, 3):
            raise ValueError(f"data fora de março de 2026 em {campo}")
        return valor
    if campo == "id_cartao" and not re.fullmatch(r"CAR-[0-9]{3}", valor):
        raise ValueError("identificador de cartão fora do padrão sintético do lote")
    return credito.valor_tipado(campo, valor)


def preparar(payloads, refs):
    contas_correntes = {conta for conta, produto, _ in refs["conta"] if produto == "CC"}
    titulares = {(conta, cliente) for conta, cliente, _, _ in refs["conta_titular"]}
    emissoes = {}
    dados = {"raw_cartoes": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.cartoes.{entidade}.v1", payload)
        dados["raw_cartoes"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, campos_originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(valor_tipado(campo, valor) for campo, valor in zip(campos, campos_originais, strict=True))
            id_registro = row[0]
            if id_registro in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {id_registro}")
            if entidade == "cartao":
                conta, titular, emissao = row[1:]
                if conta not in contas_correntes or (conta, titular) not in titulares:
                    raise ValueError(f"conta corrente ou vínculo de titularidade ausente: {id_registro}")
                emissoes[id_registro] = emissao
            else:
                cartao, data = row[1:3]
                if cartao not in emissoes:
                    raise ValueError(f"cartão ausente em {entidade}: {cartao}")
                if data < emissoes[cartao]:
                    raise ValueError(f"data anterior à emissão em {entidade}: {id_registro}")
                if entidade == "transacao" and Decimal(row[3]) <= 0:
                    raise ValueError(f"valor de compra deve ser positivo: {id_registro}")
                if entidade == "evento_cartao" and row[3] not in EVENTOS:
                    raise ValueError(f"tipo de evento fora do lote: {row[3]}")
            chaves.add(id_registro)
            bronze.append((bruto[0], numero, *campos_originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, contas_db):
    if database.exists() and database.samefile(contas_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, referencias(contas_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_cartoes"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--contas-db", type=Path, default=CONTAS_DB)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.contas_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Cartões: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
