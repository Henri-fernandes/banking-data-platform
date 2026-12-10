from __future__ import annotations

import argparse
from contextlib import closing
import csv
from datetime import date, datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "synthetic.customer_reference.v1"


def open_database(path: Path) -> sqlite3.Connection:
    if path.is_symlink():
        raise ValueError("database destination must not be a symlink")
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, isolation_level=None)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        objects = set(con.execute(
            "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall())
        version = con.execute("PRAGMA user_version").fetchone()[0]
        if not objects and version == 0:
            con.executescript((ROOT / "sql/local/001_customer_fixture.sql").read_text(encoding="utf-8"))
        elif version != 1 or objects != {
            ("raw_artifact",), ("bronze_customer_reference",), ("bronze_customer_current",)
        }:
            raise ValueError("existing database is not the customer fixture schema v1")
        return con
    except BaseException:
        con.close()
        raise


def parse_customers(payload: bytes) -> list[tuple[str, str, str]]:
    try:
        records = list(csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True))
    except (UnicodeError, csv.Error) as error:
        raise ValueError("input is not valid UTF-8 CSV") from error
    if not records or records[0] != ["customer_id", "customer_type", "state_code"]:
        raise ValueError("CSV header does not match customer fixture v1")
    if len(records) == 1:
        raise ValueError("customer fixture must contain records")
    seen = set()
    rows = []
    for row in records[1:]:
        if len(row) != 3:
            raise ValueError("each record must contain exactly three fields")
        customer_id, customer_type, state_code = row
        if not re.fullmatch(r"DEMO-[0-9]{3}", customer_id):
            raise ValueError("customer_id must be a synthetic DEMO identifier")
        if customer_id in seen:
            raise ValueError("duplicate customer_id in artifact")
        if customer_type not in ("PF", "PJ"):
            raise ValueError("customer_type must be PF or PJ in this fixture")
        if not re.fullmatch(r"[A-Z]{2}", state_code):
            raise ValueError("state_code must contain two uppercase letters")
        seen.add(customer_id)
        rows.append((customer_id, customer_type, state_code))
    return rows


def summary(con: sqlite3.Connection, artifact_id: str, reused: bool) -> dict:
    revision, status, row_count, error = con.execute(
        "SELECT revision, status, row_count, error_message FROM raw_artifact WHERE artifact_id = ?",
        (artifact_id,),
    ).fetchone()
    counts = {}
    for key, table in (("raw_artifacts", "raw_artifact"),
                       ("bronze_rows", "bronze_customer_reference"),
                       ("current_rows", "bronze_customer_current")):
        # Identifiers are fixed internal literals; input values use parameters.
        counts[key] = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    return dict(artifact_id=artifact_id, revision=revision, status=status,
                row_count=row_count, error=error, reused=reused, **counts)


def ingest(con: sqlite3.Connection, payload: bytes, reference_date: str) -> dict:
    if date.fromisoformat(reference_date).isoformat() != reference_date:
        raise ValueError("reference-date must be YYYY-MM-DD")
    digest = hashlib.sha256(payload).hexdigest()
    identity = json.dumps([SOURCE, reference_date, digest], separators=(",", ":")).encode()
    artifact_id = hashlib.sha256(identity).hexdigest()
    error = None
    try:
        rows = parse_customers(payload)
    except ValueError as rejected:
        rows, error = [], str(rejected)
    con.execute("BEGIN IMMEDIATE")
    try:
        existing = con.execute("SELECT 1 FROM raw_artifact WHERE artifact_id = ?", (artifact_id,)).fetchone()
        if existing:
            result = summary(con, artifact_id, True)
            con.commit()
            return result
        revision = con.execute(
            "SELECT coalesce(max(revision), 0) + 1 FROM raw_artifact WHERE source_name = ? AND reference_date = ?",
            (SOURCE, reference_date),
        ).fetchone()[0]
        con.execute(
            "INSERT INTO raw_artifact VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (artifact_id, SOURCE, reference_date, revision, digest, len(payload), payload,
             datetime.now(timezone.utc).isoformat(), "rejected" if error else "published", len(rows), error),
        )
        con.executemany(
            "INSERT INTO bronze_customer_reference VALUES (?, ?, ?, ?, ?)",
            [(artifact_id, number, *row) for number, row in enumerate(rows, 1)],
        )
        result = summary(con, artifact_id, False)
        con.commit()
        return result
    except BaseException:
        con.rollback()
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load the synthetic customer fixture into local tables")
    parser.add_argument("--input", type=Path, default=ROOT / "fixtures/customer_reference/2026-01-31_v1.csv")
    parser.add_argument("--database", type=Path, default=ROOT / "artifacts/customer_fixture.sqlite3")
    parser.add_argument("--reference-date", default="2026-01-31")
    args = parser.parse_args(argv)
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve():
        print("fixture: use this checkout's .venv interpreter", file=sys.stderr)
        return 1
    if bootstrap.run(ROOT, "check") != 0:
        return 1
    try:
        payload = args.input.read_bytes()
        with closing(open_database(args.database)) as con:
            result = ingest(con, payload, args.reference_date)
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "published" else 1
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"fixture: error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
