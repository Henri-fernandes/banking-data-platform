"""Carrega e concilia recebimentos e alocações de crédito no SQLite local."""

import argparse
from collections import defaultdict
from contextlib import closing
import csv
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "credito_recebimento.sqlite3"
FIXTURES = credito.ROOT / "fixtures/credito_recebimento"
DDL = credito.ROOT / "sql/local/013_credito_recebimento.sql"
APP_ID = 1111773268
FIELDS = {
    "recebimento": ("id_recebimento", "id_contrato", "dt_recebimento", "vl_recebido", "cd_moeda"),
    "alocacao": ("id_pagamento", "id_recebimento"),
}


def referencias(base):
    with closing(sqlite3.connect(base.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        if (db.execute("PRAGMA application_id").fetchone() != (credito.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de crédito fora do contrato V1")
        datas = {data for data, in db.execute("SELECT dt_data FROM dm_data")}
        pagamentos = {codigo: (contrato, data, valor, moeda)
                      for codigo, contrato, data, valor, moeda in db.execute("""
                          SELECT p.id_pagamento, c.id_contrato, p.dt_pagamento, p.vl_pago, p.cd_moeda
                          FROM ft_pagamento AS p
                          JOIN ft_parcela AS parcela
                            ON parcela.id_parcela = p.id_parcela AND parcela.cd_moeda = p.cd_moeda
                          JOIN ft_contrato AS c
                            ON c.id_contrato = parcela.id_contrato AND c.cd_moeda = p.cd_moeda
                          JOIN dm_data AS d ON d.dt_data = p.dt_pagamento
                      """)}
        if len(pagamentos) != db.execute("SELECT COUNT(*) FROM ft_pagamento").fetchone()[0]:
            raise ValueError("pagamentos de referência sem parcela, contrato, moeda ou calendário correspondente")
    return datas, pagamentos


def conciliar(dados, datas, pagamentos):
    recebimentos = {codigo: (contrato, data, valor, moeda)
                    for codigo, contrato, data, valor, moeda, _, _ in dados["silver_recebimento"]}
    alocados = defaultdict(Decimal)
    cobertos = set()
    for pagamento, recebimento, _, _ in dados["silver_alocacao"]:
        if pagamento not in pagamentos or recebimento not in recebimentos:
            raise ValueError(f"recebimento ou pagamento ausente na alocação de {pagamento}")
        contrato, data, _, moeda = recebimentos[recebimento]
        contrato_pago, data_paga, valor_pago, moeda_paga = pagamentos[pagamento]
        if (contrato, moeda) != (contrato_pago, moeda_paga):
            raise ValueError(f"contrato ou moeda incompatível na alocação de {pagamento}")
        if data not in datas or data > data_paga:
            raise ValueError(f"data de recebimento incompatível na alocação de {pagamento}")
        alocados[recebimento] += Decimal(credito.valor_tipado("vl_pago", valor_pago))
        cobertos.add(pagamento)

    for codigo, (_, _, valor, _) in recebimentos.items():
        if codigo not in alocados or alocados[codigo] != Decimal(valor):
            raise ValueError(f"valor alocado diverge do recebimento {codigo}")
    if cobertos != pagamentos.keys():
        raise ValueError("pagamento de referência sem alocação no lote")


def preparar(payloads, base):
    datas, pagamentos = referencias(base)
    dados = {"raw_credito_recebimento": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.credito_recebimento.{entidade}.v1", payload)
        dados["raw_credito_recebimento"].append(bruto)
        bronze, silver, chaves = [], [], set()
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            tipados = tuple(credito.valor_tipado(campo, valor) for campo, valor in zip(campos, row, strict=True))
            if tipados[0] in chaves:
                raise ValueError(f"chave duplicada em {entidade}: {tipados[0]}")
            chaves.add(tipados[0])
            bronze.append((bruto[0], numero, *row))
            silver.append((*tipados, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    conciliar(dados, datas, pagamentos)
    return dados


def carregar(database, payloads, base):
    if database.exists() and database.samefile(base):
        raise ValueError("o banco de saída deve ser diferente do banco de referência")
    dados = preparar(payloads, base)
    mode = credito.gravar(database, dados, DDL, APP_ID, {})
    return {"modo": mode, "artefatos": len(dados["raw_credito_recebimento"]),
            **{name: len(dados[f"silver_{name}"]) for name in FIELDS}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--credito-db", type=Path, default=credito.DATABASE)
    args = parser.parse_args(argv)
    try:
        payloads = {name: (args.fixtures / f"{name}_v1.csv").read_bytes() for name in FIELDS}
        result = carregar(args.database, payloads, args.credito_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Recebimentos de crédito: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
