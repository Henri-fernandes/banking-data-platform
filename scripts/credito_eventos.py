"""Publica localmente o lote de garantias, renegociações e cobrança."""

import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys

import credito


DATABASE = credito.ARTIFACTS / "credito_eventos.sqlite3"
FIXTURES = credito.ROOT / "fixtures/credito_eventos"
DDL = credito.ROOT / "sql/local/008_credito_eventos.sql"
APP_ID = 1111773264
FIELDS = {
    "tipo_garantia": ("cd_tipo_garantia", "nm_tipo_garantia"),
    "garantia": ("id_garantia", "id_contrato", "cd_tipo_garantia", "dt_registro", "vl_declarado", "cd_moeda"),
    "renegociacao": ("id_renegociacao", "id_contrato", "dt_renegociacao", "cd_resultado"),
    "cobranca": ("id_cobranca", "id_parcela", "dt_cobranca", "cd_canal", "cd_resultado"),
}
VIEWS = {"tipo_garantia": "dm_tipo_garantia", "garantia": "ft_garantia",
         "renegociacao": "ft_renegociacao", "cobranca": "ft_cobranca"}
REFERENCES = {"id_contrato": "ft_contrato", "id_parcela": "ft_parcela", "dt_data": "dm_data"}


def preparar(payloads, base):
    with closing(sqlite3.connect(base.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("PRAGMA application_id").fetchone() != (credito.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)):
            raise ValueError("referência de crédito fora do contrato V1")
        refs = {key: {row[0] for row in db.execute(f"SELECT {key} FROM {table}")}
                for key, table in REFERENCES.items()}

    dados = {"raw_credito_evento": []}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = credito.artefato(f"synthetic.credito_evento.{entidade}.v1", payload)
        dados["raw_credito_evento"].append(bruto)
        bronze, silver = [], []
        for numero, row in enumerate(credito.ler_registros(entidade, payload, campos), 1):
            tipados = []
            for campo, valor in zip(campos, row, strict=True):
                typed = credito.valor_tipado(campo, valor)
                reference = "dt_data" if campo.startswith("dt_") else campo
                if reference in refs and typed not in refs[reference]:
                    raise ValueError(f"referência ausente em {entidade}, registro {numero}: {campo}")
                tipados.append(typed)
            bronze.append((bruto[0], numero, *row))
            silver.append((*tipados, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, base):
    dados = preparar(payloads, base)
    mode = credito.gravar(database, dados, DDL, APP_ID, VIEWS)
    return {"modo": mode, "artefatos": len(dados["raw_credito_evento"]),
            **{view: len(dados[f"silver_{name}"]) for name, view in VIEWS.items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--credito-db", type=Path, default=credito.DATABASE)
    args = parser.parse_args(argv)
    try:
        paths = {name: args.fixtures / f"{name}_v1.csv" for name in FIELDS}
        if args.database.exists() and any(args.database.samefile(path) for path in (*paths.values(), args.credito_db)):
            raise ValueError("o banco de saída deve ser diferente das entradas")
        result = carregar(args.database, {name: path.read_bytes() for name, path in paths.items()}, args.credito_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Eventos de crédito: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
