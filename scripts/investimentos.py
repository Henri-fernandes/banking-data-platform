"""Carrega produtos, aplicações e resgates de varejo em SQLite."""

import argparse
from contextlib import closing
import csv
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "investimentos.sqlite3"
FIXTURES = credito.ROOT / "fixtures/investimentos"
DDL = credito.ROOT / "sql/local/019_investimentos.sql"
APP_ID = 1111773274
FIELDS = {
    "produto": ("cd_produto", "nm_produto"),
    "aplicacao": ("id_aplicacao", "id_cliente", "cd_produto", "dt_aplicacao", "vl_aplicado", "cd_moeda"),
    "resgate": ("id_resgate", "id_aplicacao", "dt_resgate", "vl_resgatado", "cd_moeda"),
}


def clientes_cadastrados(database):
    with closing(credito.open_snapshot(database)) as db:
        return {
            row[0] for row in db.execute(
                "SELECT customer_id FROM silver_customer_geography WHERE release_id = ?",
                (credito.PUBLICACAO,),
            )
        }


def validar_evento(entidade, row, clientes, produtos, aplicacoes):
    if entidade == "aplicacao":
        aplicacao, cliente, produto, data, valor, moeda = row
        if cliente not in clientes or produto not in produtos:
            raise ValueError(f"cliente ou produto ausente na aplicação: {aplicacao}")
        if Decimal(valor) <= 0:
            raise ValueError(f"valor aplicado deve ser positivo: {aplicacao}")
        aplicacoes[aplicacao] = (data, moeda)
    else:
        resgate, aplicacao, data, valor, moeda = row
        if aplicacao not in aplicacoes:
            raise ValueError(f"aplicação ausente no resgate: {resgate}")
        data_aplicacao, moeda_aplicacao = aplicacoes[aplicacao]
        if data < data_aplicacao or moeda != moeda_aplicacao or Decimal(valor) <= 0:
            raise ValueError(f"data, moeda ou valor incompatível no resgate: {resgate}")


def preparar(payloads, clientes):
    produtos, aplicacoes = set(), {}
    dados = {"raw_investimentos": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.investimentos.{entidade}.v1", payload)
        dados["raw_investimentos"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if entidade == "produto":
                produtos.add(chave)
            else:
                validar_evento(entidade, row, clientes, produtos, aplicacoes)
            if entidade == "aplicacao":
                row += (credito.PUBLICACAO,)
            chaves.add(chave)
            bronze.append((bruto[0], numero, *originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, clientes_db):
    if database.exists() and database.samefile(clientes_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, clientes_cadastrados(clientes_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_investimentos"]),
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
        print(f"Investimentos: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
