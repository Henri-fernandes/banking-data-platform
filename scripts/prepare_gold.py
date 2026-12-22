"""Reconstrói e confere os oito snapshots locais da Gold em um diretório novo."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

import contas
import credito
import credito_eventos
import customer_geography as geography
import customer_geography_scale as scale
import mercado
import movimentos
import produtos_calendario as produtos
import tesouraria
import verify_gold


ARTIFACTS = credito.ARTIFACTS
CAPTURES = {
    "ibge_states_capture.json": "e6824f43d8865ca961513a8e453c00b4aea9d248f985bc05360561e825a03b42",
    "sgs_2026_s1.json": "b7a190c5e16c4717e4ad778eebf5816690e7cea69e1c301bd6d7f93d629230d7",
}
IBGE_CAPTURED_AT = "2026-12-10T20:20:22.421356+00:00"
SGS_CAPTURE_DATE = "2026-12-17"


def checked_capture(name, payload):
    if geography.digest(payload) != CAPTURES[name]:
        raise ValueError(f"captura difere do recorte publicado: {name}")
    return mercado.decode(payload)


def frozen_captures(directory):
    snapshots = {}
    for name in CAPTURES:
        path = directory / name
        if not path.is_file():
            raise ValueError(f"captura publicada ausente: {name}")
        snapshots[name] = checked_capture(name, path.read_bytes())
    return snapshots


def recover_captures():
    received = geography.fetch_states()
    ibge = geography.make_capture(geography.capture_payload(received), IBGE_CAPTURED_AT)
    with ThreadPoolExecutor(max_workers=len(mercado.SERIES)) as pool:
        payloads = dict(zip(mercado.SERIES, pool.map(mercado.download, mercado.SERIES), strict=True))
    envelopes = {
        "ibge_states_capture.json": ibge,
        "sgs_2026_s1.json": {"dt_captura": SGS_CAPTURE_DATE, "payloads": payloads},
    }
    # As datas históricas só são aceitas quando os envelopes completos têm os hashes publicados.
    return {
        name: checked_capture(name, (json.dumps(envelope, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        for name, envelope in envelopes.items()
    }


def fixtures(directory, fields):
    return {name: (directory / f"{name}_v1.csv").read_bytes() for name in fields}


def build(directory, captures):
    clientes = directory / "customer_geography_scale_pilot.sqlite3"
    calendario = directory / "produtos_calendario.sqlite3"
    cadastro = directory / "contas.sqlite3"
    base_credito = directory / "credito.sqlite3"
    with closing(geography.open_database(clientes)) as connection:
        report = scale.run_batch(connection, captures["ibge_states_capture.json"])
    if credito.PUBLICACAO not in {row["release_id"] for row in report["references"]}:
        raise ValueError("captura do IBGE gera uma publicação cadastral diferente")
    produtos.carregar(calendario, produtos.CSV.read_bytes())
    contas.carregar(cadastro, (contas.FIXTURES / "conta_v1.csv").read_bytes(),
                    (contas.FIXTURES / "titular_v1.csv").read_bytes(), calendario, clientes)
    movimentos.carregar(directory / "movimentos.sqlite3", movimentos.CSV.read_bytes(), cadastro, calendario)
    credito.carregar(base_credito, fixtures(credito.FIXTURES, credito.FIELDS), clientes, calendario)
    credito_eventos.carregar(directory / "credito_eventos.sqlite3",
                             fixtures(credito_eventos.FIXTURES, credito_eventos.FIELDS), base_credito)
    data, views, _ = mercado.preparar(captures["sgs_2026_s1.json"], base_credito)
    credito.gravar(directory / "mercado.sqlite3", data, mercado.DDL, mercado.APP_ID, {}, projecoes=views)
    tesouraria.carregar(directory / "tesouraria.sqlite3", fixtures(tesouraria.FIXTURES, tesouraria.FIELDS), base_credito)


def prepare(output, capture_dir, *, public_sources=False):
    output = output.resolve()
    if output.exists():
        raise ValueError(f"o diretório de saída já existe: {output}")
    captures = recover_captures() if public_sources else frozen_captures(capture_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".gold-", dir=output.parent) as tmp:
        staged = Path(tmp) / "snapshots"
        staged.mkdir()
        build(staged, captures)
        result = verify_gold.run(staged)
        staged.rename(output)
    return {"diretorio": str(output), "snapshots": len(verify_gold.SNAPSHOTS), **result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ARTIFACTS / "gold-local")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--capture-dir", type=Path, default=ARTIFACTS, help="diretório das capturas locais")
    source.add_argument("--public-sources", action="store_true", help="recupera o recorte fixo nas APIs públicas")
    args = parser.parse_args(argv)
    try:
        report = prepare(args.output_dir, args.capture_dir, public_sources=args.public_sources)
    except (OSError, ValueError, KeyError, IndexError, TypeError, csv.Error, sqlite3.Error) as exc:
        print(f"Preparação Gold: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
