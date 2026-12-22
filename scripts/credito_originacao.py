"""Carrega propostas, decisões e vínculos de contrato no SQLite local."""

import argparse
from contextlib import closing
import csv
from datetime import date
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "credito_originacao.sqlite3"
FIXTURES = credito.ROOT / "fixtures/credito_originacao"
DDL = credito.ROOT / "sql/local/011_credito_originacao.sql"
APP_ID = 1111773267
FIELDS = {
    "proposta": ("id_proposta", "id_cliente", "cd_modalidade", "dt_proposta",
                 "vl_solicitado", "cd_moeda", "id_publicacao_cliente"),
    "decisao": ("id_decisao", "id_proposta", "dt_decisao", "cd_resultado"),
    "proposta_contrato": ("id_contrato", "id_proposta", "id_decisao"),
}


def referencias(base, clientes_db):
    with closing(credito.open_snapshot(clientes_db)) as db:
        release = db.execute(
            "SELECT reference_date, revision FROM dataset_release WHERE release_id = ?", (credito.PUBLICACAO,),
        ).fetchone()
        if release is None or tuple(release) != ("2026-03-31", 1):
            raise ValueError("publicação de clientes fora do recorte")
        clientes = {tuple(row) for row in db.execute(
            "SELECT customer_id, release_id FROM silver_customer_geography WHERE release_id = ?", (credito.PUBLICACAO,),
        )}
    with closing(sqlite3.connect(base.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if (db.execute("PRAGMA application_id").fetchone() != (credito.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de crédito fora do contrato V1")
        datas = {valor for valor, in db.execute("SELECT dt_data FROM dm_data")}
        modalidades = {valor for valor, in db.execute("SELECT cd_modalidade FROM dm_modalidade")}
        contratos = {codigo: (cliente, publicacao, modalidade, moeda, data)
                     for codigo, cliente, publicacao, modalidade, moeda, data in db.execute("""
                         SELECT id_contrato, id_cliente, id_publicacao_cliente, cd_modalidade, cd_moeda, dt_contrato
                         FROM ft_contrato
                     """)}
    return clientes, datas, modalidades, contratos


def tipar(campo, valor, datas):
    if campo.startswith("dt_"):
        if date.fromisoformat(valor).isoformat() != valor or valor[:7] != "2026-03" or valor not in datas:
            raise ValueError(f"data fora do calendário ou recorte em {campo}: {valor}")
        return valor
    if campo == "id_publicacao_cliente":
        return valor
    return credito.valor_tipado(campo, valor)


def validar_vinculos(registros, clientes, modalidades, contratos):
    propostas = {}
    for codigo, cliente, modalidade, data, _, moeda, publicacao in registros["proposta"]:
        if (cliente, publicacao) not in clientes or modalidade not in modalidades:
            raise ValueError(f"cliente, publicação ou modalidade ausente em {codigo}")
        propostas[codigo] = (cliente, publicacao, modalidade, moeda, data)

    decisoes = {}
    for codigo, proposta, data, _ in registros["decisao"]:
        if proposta not in propostas or data < propostas[proposta][-1]:
            raise ValueError(f"proposta ausente ou decisão anterior à proposta em {codigo}")
        decisoes[codigo] = (proposta, data)

    for contrato, proposta, decisao in registros["proposta_contrato"]:
        if contrato not in contratos or proposta not in propostas or decisao not in decisoes:
            raise ValueError(f"referência ausente no vínculo de {contrato}")
        proposta_decisao, data_decisao = decisoes[decisao]
        contexto_contrato, data_contrato = contratos[contrato][:-1], contratos[contrato][-1]
        if proposta_decisao != proposta or data_decisao > data_contrato or propostas[proposta][:-1] != contexto_contrato:
            raise ValueError(f"proposta, decisão ou contexto incompatível com o contrato {contrato}")


def preparar(payloads, base, clientes_db):
    clientes, datas, modalidades, contratos = referencias(base, clientes_db)
    dados = {"raw_credito_originacao": []}
    registros = {}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.credito_originacao.{entidade}.v1", payload)
        dados["raw_credito_originacao"].append(bruto)
        bronze, silver, tipados = [], [], []
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            typed = tuple(tipar(campo, valor, datas) for campo, valor in zip(campos, row, strict=True))
            bronze.append((bruto[0], numero, *row))
            silver.append((*typed, bruto[0], numero))
            tipados.append(typed)
        if len({row[0] for row in tipados}) != len(tipados):
            raise ValueError(f"chave duplicada em {entidade}")
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
        registros[entidade] = tipados
    validar_vinculos(registros, clientes, modalidades, contratos)
    return dados


def carregar(database, payloads, base, clientes_db):
    if database.exists() and any(database.samefile(path) for path in (base, clientes_db)):
        raise ValueError("o banco de saída deve ser diferente dos bancos de referência")
    dados = preparar(payloads, base, clientes_db)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_credito_originacao"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--credito-db", type=Path, default=credito.DATABASE)
    parser.add_argument("--clientes-db", type=Path, default=credito.CLIENTES_DB)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.credito_db, args.clientes_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Originação de crédito: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
