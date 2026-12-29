"""Carrega transferências Pix, eventos e devoluções em SQLite."""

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


DATABASE = credito.ARTIFACTS / "pix.sqlite3"
CONTAS_DB = credito.ARTIFACTS / "contas.sqlite3"
FIXTURES = credito.ROOT / "fixtures/pix"
DDL = credito.ROOT / "sql/local/022_pix.sql"
APP_ID = 1111773277
CONTA_FIELDS = ("id_conta", "cd_produto", "id_artefato")
FIELDS = {
    "transferencia": ("id_transferencia", "id_conta_origem", "id_conta_destino",
                      "dt_transferencia", "vl_transferencia", "cd_moeda"),
    "evento_transferencia": ("id_evento", "id_transferencia", "dt_evento", "tp_evento"),
    "devolucao": ("id_devolucao", "id_transferencia", "dt_devolucao", "vl_devolucao", "cd_moeda"),
}


def contas_cadastradas(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (contas.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("referência de contas fora do contrato V1")
        return db.execute(f"SELECT {', '.join(CONTA_FIELDS)} FROM silver_conta ORDER BY id_conta").fetchall()


def validar_transferencia(row, contas_correntes):
    transferencia, origem, destino, _, valor, _ = row
    if origem == destino or origem not in contas_correntes or destino not in contas_correntes:
        raise ValueError(f"contas correntes distintas são obrigatórias na transferência: {transferencia}")
    if Decimal(valor) <= 0:
        raise ValueError(f"valor da transferência deve ser positivo: {transferencia}")


def validar_vinculo(entidade, row, transferencias):
    evento, transferencia, data = row[:3]
    if transferencia not in transferencias:
        raise ValueError(f"transferência ausente em {entidade}: {evento}")
    data_original, moeda = transferencias[transferencia]
    if data < data_original:
        raise ValueError(f"data anterior à transferência em {entidade}: {evento}")
    if entidade == "devolucao" and (Decimal(row[3]) <= 0 or row[4] != moeda):
        raise ValueError(f"valor ou moeda incompatível na devolução: {evento}")
    if entidade == "evento_transferencia" and not credito.IDENTIFICADOR.fullmatch(row[3]):
        raise ValueError(f"código de tipo inválido no evento: {evento}")


def preparar(payloads, contas_ref):
    dados = {"raw_pix": []}
    contas_correntes = {conta for conta, produto, _ in contas_ref if produto == "CC"}
    transferencias = {}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.pix.{entidade}.v1", payload)
        dados["raw_pix"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if entidade == "transferencia":
                validar_transferencia(row, contas_correntes)
                transferencias[chave] = (row[3], row[5])
            else:
                validar_vinculo(entidade, row, transferencias)
            chaves.add(chave)
            bronze.append((bruto[0], numero, *originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, contas_db):
    if database.exists() and database.samefile(contas_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, contas_cadastradas(contas_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_pix"]),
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
        print(f"Pix: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
