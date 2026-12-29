"""Carrega autorizações, agendamentos e ocorrências de débito automático."""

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


DATABASE = credito.ARTIFACTS / "debito_automatico.sqlite3"
CONTAS_DB = credito.ARTIFACTS / "contas.sqlite3"
FIXTURES = credito.ROOT / "fixtures/debito_automatico"
DDL = credito.ROOT / "sql/local/024_debito_automatico.sql"
APP_ID = 1111773279
TITULAR_FIELDS = ("id_conta", "id_cliente", "id_publicacao_cliente", "id_artefato")
FIELDS = {
    "autorizacao": ("id_autorizacao", "id_conta", "id_cliente", "dt_autorizacao", "cd_convenio"),
    "agendamento": ("id_agendamento", "id_autorizacao", "dt_prevista", "vl_agendado", "cd_moeda"),
    "ocorrencia": ("id_ocorrencia", "id_agendamento", "dt_ocorrencia", "tp_ocorrencia"),
}


def titulares_cadastrados(database):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (contas.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("referência de titulares fora do contrato V1")
        columns = ", ".join(TITULAR_FIELDS)
        return db.execute(f"SELECT {columns} FROM silver_conta_titular ORDER BY id_conta, id_cliente").fetchall()


def preparar(payloads, titulares):
    publicacoes = {(conta, cliente): publicacao for conta, cliente, publicacao, _ in titulares}
    autorizacoes, agendamentos = {}, {}
    dados = {"raw_debito_automatico": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.debito_automatico.{entidade}.v1", payload)
        dados["raw_debito_automatico"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if entidade == "autorizacao":
                vinculo = row[1:3]
                if vinculo not in publicacoes:
                    raise ValueError(f"titularidade ausente na autorização: {chave}")
                autorizacoes[chave] = row[3]
                row += (publicacoes[vinculo],)
            elif entidade == "agendamento":
                _, autorizacao, data, valor, _ = row
                if autorizacao not in autorizacoes:
                    raise ValueError(f"autorização ausente no agendamento: {chave}")
                inicio = autorizacoes[autorizacao]
                if data < inicio or Decimal(valor) <= 0:
                    raise ValueError(f"data ou valor incompatível no agendamento: {chave}")
                agendamentos[chave] = inicio
            else:
                _, agendamento, data, tipo = row
                if agendamento not in agendamentos:
                    raise ValueError(f"agendamento ausente na ocorrência: {chave}")
                if data < agendamentos[agendamento] or not credito.IDENTIFICADOR.fullmatch(tipo):
                    raise ValueError(f"data ou tipo incompatível na ocorrência: {chave}")
            chaves.add(chave)
            bronze.append((bruto[0], numero, *originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, contas_db):
    if database.exists() and database.samefile(contas_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, titulares_cadastrados(contas_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_debito_automatico"]),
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
        print(f"Débito automático: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
