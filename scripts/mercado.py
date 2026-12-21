"""Captura o recorte público do SGS e publica um snapshot SQLite conciliado."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

import credito
from customer_contract import write_report
from customer_geography import unique_object
from produtos_calendario import calendario


ROOT = credito.ROOT
DATABASE = credito.ARTIFACTS / "mercado.sqlite3"
CAPTURE = credito.ARTIFACTS / "sgs_2026_s1.json"
CATALOG = ROOT / "metadata/sgs.v1.json"
DDL = ROOT / "sql/local/009_mercado.sql"
APP_ID = 1111773265
SERIES = {
    "1": ("CAMBIO", "BRL_USD", 122),
    "10813": ("CAMBIO", "BRL_USD", 122),
    "11": ("JUROS", "PCT_DIA", 122),
    "432": ("JUROS", "PCT_ANO", 181),
}
CATALOG_FIELDS = ("cd_serie", "nm_serie", "cd_grupo", "cd_unidade", "nm_fornecedor", "url_fonte", "cd_licenca")
PERIODO = (date(2026, 1, 1), date(2026, 6, 30))
VALOR = re.compile(r"[+-]?[0-9]{1,12}(?:\.[0-9]{1,6})?")


def decode(payload):
    return json.loads(payload, object_pairs_hook=unique_object)


def source(code):
    return (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"
            "?formato=json&dataInicial=01%2F01%2F2026&dataFinal=30%2F06%2F2026")


def download(code):
    with urlopen(source(code), timeout=20) as response:
        body = response.read(65537)
    if len(body) > 65536:
        raise ValueError(f"resposta maior que o limite do lote: SGS {code}")
    return body.hex()


def preparar(snapshot, calendario_db=credito.DATABASE):
    processed = {key: [] for key in ("raw_sgs", "bronze_serie", "bronze_observacao", "silver_serie", "silver_observacao")}
    stamp = snapshot["dt_captura"]
    if date.fromisoformat(stamp).isoformat() != stamp or set(snapshot["payloads"]) != SERIES.keys():
        raise ValueError("manifesto de captura inválido")
    catalog_bytes = CATALOG.read_bytes()
    catalog = decode(catalog_bytes)
    if not isinstance(catalog, list) or len(catalog) != len(SERIES):
        raise ValueError("catálogo local incompleto")
    catalog_raw = credito.artefato("catalogo.sgs.v1", catalog_bytes)
    processed["raw_sgs"].append((*catalog_raw, "repo:metadata/sgs.v1.json", stamp))
    groups = {}
    for n, row in enumerate(catalog, 1):
        if (not isinstance(row, dict) or set(row) != set(CATALOG_FIELDS)
                or any(not isinstance(row[k], str) or not row[k].strip() for k in CATALOG_FIELDS)):
            raise ValueError("metadados da série inválidos")
        code = row["cd_serie"]
        if (code in groups or code not in SERIES or
                (row["cd_grupo"], row["cd_unidade"]) != SERIES[code][:2]):
            raise ValueError(f"metadados divergentes para SGS {code}")
        groups[code] = row["cd_grupo"]
        values = tuple(row[k] for k in CATALOG_FIELDS)
        processed["bronze_serie"].append((catalog_raw[0], n, *values))
        processed["silver_serie"].append((int(code), *values[1:], catalog_raw[0], n))
    date_sets = {}
    for code, (_, _, size) in SERIES.items():
        payload = bytes.fromhex(snapshot["payloads"][code])
        entries = decode(payload)
        if not isinstance(entries, list) or len(entries) != size:
            raise ValueError(f"volume de observações divergente para SGS {code}")
        raw = credito.artefato(f"sgs.{code}", payload)
        processed["raw_sgs"].append((*raw, source(code), stamp))
        dates = set()
        for n, row in enumerate(entries, 1):
            if (not isinstance(row, dict) or set(row) != {"data", "valor"}
                    or not isinstance(row["data"], str) or not isinstance(row["valor"], str)
                    or not VALOR.fullmatch(row["valor"])):
                raise ValueError(f"observação inválida na série SGS {code}, registro {n}")
            day = datetime.strptime(row["data"], "%d/%m/%Y").date()
            if (day.strftime("%d/%m/%Y") != row["data"] or not PERIODO[0] <= day <= PERIODO[1]
                    or day in dates):
                raise ValueError(f"data duplicada ou fora do recorte na série SGS {code}")
            dates.add(day)
            processed["bronze_observacao"].append((raw[0], n, code, row["data"], row["valor"]))
            value = Decimal(row["valor"])
            processed["silver_observacao"].append((int(code), day.isoformat(), format(value or Decimal(0), ".6f"), raw[0], n))
        date_sets[code] = dates
    if date_sets["1"] != date_sets["10813"]:
        raise ValueError("datas de compra e venda divergentes")
    calendar = list(calendario(*PERIODO))
    with closing(sqlite3.connect(calendario_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT * FROM dm_data ORDER BY dt_data").fetchall() != calendar:
            raise ValueError("calendário SQLite difere da referência publicada")
    views = {"dm_serie": processed["silver_serie"]}
    for group, view in (("CAMBIO", "ft_cambio"), ("JUROS", "ft_juros")):
        views[view] = [row for row in processed["silver_observacao"] if groups[str(row[0])] == group]
    return processed, views, calendar


def capturar():
    if not CAPTURE.exists():
        with ThreadPoolExecutor(max_workers=len(SERIES)) as pool:
            payloads = dict(zip(SERIES, pool.map(download, SERIES), strict=True))
        snapshot = {"dt_captura": datetime.now(timezone.utc).date().isoformat(), "payloads": payloads}
        preparar(snapshot)
        CAPTURE.parent.mkdir(parents=True, exist_ok=True)
        # Um segundo executor pode gerar outra captura, mas apenas um publica o arquivo.
        with TemporaryDirectory(dir=CAPTURE.parent) as temp:
            candidate = Path(temp) / "captura.json"
            write_report(candidate, snapshot)
            try:
                os.link(candidate, CAPTURE)
            except FileExistsError:
                pass
    return decode(CAPTURE.read_bytes())


def main():
    try:
        data, views, _ = preparar(capturar())
        mode = credito.gravar(DATABASE, data, DDL, APP_ID, {}, projecoes=views)
        print(json.dumps({"modo": mode, **{name: len(rows) for name, rows in views.items()}}))
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        print(f"Mercado: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
