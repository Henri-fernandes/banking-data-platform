"""Carrega produtos, apólices e avisos de sinistro em SQLite."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "seguros.sqlite3"
FIXTURES = credito.ROOT / "fixtures/seguros"
DDL = credito.ROOT / "sql/local/020_seguros.sql"
APP_ID = 1111773275
FIELDS = {
    "produto": ("cd_produto", "nm_produto"),
    "apolice": ("id_apolice", "id_cliente", "cd_produto", "dt_inicio", "dt_fim"),
    "sinistro": ("id_sinistro", "id_apolice", "dt_ocorrencia", "dt_aviso", "tp_sinistro"),
}


def clientes_cadastrados(database):
    with closing(credito.open_snapshot(database)) as db:
        return {
            cliente for cliente, in db.execute(
                "SELECT customer_id FROM silver_customer_geography WHERE release_id = ?",
                (credito.PUBLICACAO,),
            )
        }


def validar_apolice(row, clientes, produtos):
    apolice, cliente, produto, inicio, fim = row
    if cliente not in clientes or produto not in produtos:
        raise ValueError(f"cliente ou produto ausente na apólice: {apolice}")
    if inicio > fim:
        raise ValueError(f"vigência invertida na apólice: {apolice}")


def validar_sinistro(row, apolices):
    aviso, apolice, ocorrencia, comunicado, tipo = row
    if apolice not in apolices:
        raise ValueError(f"apólice ausente no aviso: {aviso}")
    if comunicado < ocorrencia:
        raise ValueError(f"aviso anterior à ocorrência: {aviso}")
    if not credito.IDENTIFICADOR.fullmatch(tipo):
        raise ValueError(f"código de tipo inválido no aviso: {aviso}")


def preparar(payloads, clientes):
    dados = {"raw_seguros": []}
    chaves_por_entidade = {}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.seguros.{entidade}.v1", payload)
        dados["raw_seguros"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, originais in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            row = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, originais, strict=True))
            chave = row[0]
            if chave in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {chave}")
            if entidade == "apolice":
                validar_apolice(row, clientes, chaves_por_entidade["produto"])
                row += (credito.PUBLICACAO,)
            elif entidade == "sinistro":
                validar_sinistro(row, chaves_por_entidade["apolice"])
            chaves.add(chave)
            bronze.append((bruto[0], numero, *originais))
            silver.append((*row, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
        chaves_por_entidade[entidade] = chaves
    return dados


def carregar(database, payloads, clientes_db):
    if database.exists() and database.samefile(clientes_db):
        raise ValueError("o banco de saída deve ser diferente da referência")
    dados = preparar(payloads, clientes_cadastrados(clientes_db))
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_seguros"]),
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
        print(f"Seguros: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
