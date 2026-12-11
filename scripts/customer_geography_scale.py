"""Generate and publish the local 300-customer / three-reference pilot offline."""
from __future__ import annotations

import argparse
from contextlib import closing
import csv
from datetime import date
import io
import json
from pathlib import Path
import sqlite3
import sys

import customer_geography as pilot

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "metadata/customer_geography_scale.v1.json"
CONFIG_BYTES = CONFIG_PATH.read_bytes()
CONFIG = json.loads(CONFIG_BYTES)
PIPELINE_ID = f"{CONFIG['contract_id']}.v{CONFIG['version']}"
SEED_PATH = ROOT / "fixtures/customer_reference/2026-01-31_v2.csv"
if (CONFIG["version"] != 1 or CONFIG["algorithm_version"] != 1
        or type(CONFIG["customer_count"]) is not int or not 3 <= CONFIG["customer_count"] <= 999
        or CONFIG["seed_file"] != SEED_PATH.relative_to(ROOT).as_posix()
        or CONFIG["preserved_seed_ids"] != ["DEMO-001", "DEMO-002", "DEMO-003"]
        or len(CONFIG["reference_dates"]) != 3
        or sorted(set(CONFIG["reference_dates"])) != CONFIG["reference_dates"]
        or any(date.fromisoformat(d).isoformat() != d for d in CONFIG["reference_dates"])):
    raise ValueError("unsupported scale generator configuration")


def generate_customers(states, seed_payload=None):
    seed_payload = SEED_PATH.read_bytes() if seed_payload is None else seed_payload
    if pilot.digest(seed_payload) != CONFIG["seed_sha256"]:
        raise ValueError("seed differs from the approved v2 fixture")
    rows = pilot.customer.parse_customers(seed_payload)
    states = sorted(states, key=lambda row: row[0])
    codes = [row[1] for row in states]
    if (len(states) != pilot.STATE_CONTRACT["expected_rows"] or len(set(codes)) != len(codes)
            or [row[0] for row in rows] != CONFIG["preserved_seed_ids"]
            or any(row[2] not in codes for row in rows)):
        raise ValueError("seed or state catalogue is incompatible with the generator")
    for number in range(4, CONFIG["customer_count"] + 1):
        rows.append((f"DEMO-{number:03d}", "PF" if number % 2 else "PJ", codes[(number - 4) % len(codes)]))
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow([field["name"] for field in pilot.customer.CONTRACT["columns"]])
    writer.writerows(rows)
    payload = stream.getvalue().encode("utf-8")
    if len(pilot.customer.parse_customers(payload)) != CONFIG["customer_count"]:
        raise ValueError("generated customer count differs from configuration")
    return payload


def run_batch(con, capture):
    states = pilot.capture_payload(capture)
    payload = generate_customers(pilot.parse_states(states))
    state_date = pilot.utc(capture["captured_at"])[:10]
    state_id = pilot.artifact_identity(pilot.STATE_CONTRACT["source_name"], state_date, states)
    source = pilot.customer.CONTRACT["source_name"]
    customers = {d: pilot.artifact_identity(source, d, payload) for d in CONFIG["reference_dates"]}
    releases = {d: pilot.digest(pilot.canonical([source, d, identity, state_id, pilot.BUNDLE_HASH]).encode())
                for d, identity in customers.items()}
    expected_raw = {state_id, *customers.values()}
    expected_releases = set(releases.values())
    existing_raw = {row[0] for row in con.execute("SELECT artifact_id FROM raw_artifact")}
    existing_releases = {row[0] for row in con.execute("SELECT release_id FROM dataset_release")}
    if existing_raw - expected_raw or existing_releases - expected_releases or con.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("database contains data outside this scale batch; use a separate file")
    pilot.ingest(con, "states", states, state_date, capture["captured_at"])
    references = []
    for reference in CONFIG["reference_dates"]:
        artifact = pilot.ingest(con, "customers", payload, reference)
        publication = pilot.publish(con, artifact["artifact_id"], state_id)
        if publication["status"] != "published" or publication["release_id"] != releases[reference]:
            raise ValueError("reference publication did not match the scale batch")
        references.append(dict(reference_date=reference, customer_artifact_id=artifact["artifact_id"], **publication))
    counts = {key: con.execute(statement).fetchone()[0] for key, statement in (
        ("raw_artifacts", "SELECT count(*) FROM raw_artifact"),
        ("states", "SELECT count(*) FROM bronze_state_reference"),
        ("bronze_customers", "SELECT count(*) FROM bronze_customer_reference"),
        ("releases", "SELECT count(*) FROM dataset_release"),
        ("silver_rows", "SELECT count(*) FROM silver_customer_geography"),
        ("distinct_customers", "SELECT count(DISTINCT customer_id) FROM silver_customer_geography"))}
    expected_rows = CONFIG["customer_count"] * len(CONFIG["reference_dates"])
    expected_counts = dict(raw_artifacts=4, states=pilot.STATE_CONTRACT["expected_rows"], bronze_customers=expected_rows,
                           releases=3, silver_rows=expected_rows, distinct_customers=CONFIG["customer_count"])
    per_date = dict(con.execute("SELECT reference_date,count(*) FROM silver_customer_geography GROUP BY reference_date"))
    if (counts != expected_counts or per_date != {d: CONFIG["customer_count"] for d in CONFIG["reference_dates"]}
            or con.execute("PRAGMA foreign_key_check").fetchall() or con.execute("PRAGMA integrity_check").fetchone()[0] != "ok"):
        raise ValueError("scale batch reconciliation failed")
    return dict(pipeline_id=PIPELINE_ID, status="published", capture_mode="cached_only", counts=counts, references=references,
                generator=dict(contract_id=CONFIG["contract_id"], version=CONFIG["version"], algorithm_version=CONFIG["algorithm_version"],
                               config_sha256=pilot.digest(CONFIG_BYTES), code_sha256=pilot.digest(Path(__file__).read_bytes()),
                               seed_sha256=CONFIG["seed_sha256"], generated_csv_sha256=pilot.digest(payload)),
                state_artifact_id=state_id, state_payload_sha256=pilot.digest(states),
                contract_bundle_sha256=pilot.BUNDLE_HASH, completed_at=pilot.utc())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT / "artifacts/customer_geography_scale_pilot.sqlite3")
    parser.add_argument("--states-snapshot", type=Path, default=ROOT / "artifacts/ibge_states_capture.json")
    args = parser.parse_args(argv)
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve() or bootstrap.run(ROOT, "check"):
        return 1
    try:
        report_path = args.database.with_suffix(".quality.json")
        paths = (args.database, report_path, args.states_snapshot, SEED_PATH, CONFIG_PATH)
        if len({p.resolve() for p in paths}) != len(paths):
            raise ValueError("database, report and inputs must have distinct paths")
        protected = [ROOT / "artifacts" / name for name in (
            "customer_geography_pilot.sqlite3", "customer_geography_pilot.quality.json",
            "customer_fixture.sqlite3", "databricks_customer_fixture_report.json")]
        for output in (args.database, report_path):
            if any(output.resolve() == p.resolve() or (output.exists() and p.exists() and output.samefile(p)) for p in protected):
                raise ValueError("scale output cannot replace an existing pilot artifact")
        if report_path.exists():
            previous = pilot.read_json_file(report_path)
            if not isinstance(previous, dict) or previous.get("pipeline_id") != PIPELINE_ID:
                raise ValueError("existing report belongs to another application")
        capture = pilot.read_json_file(args.states_snapshot)
        states = pilot.capture_payload(capture)
        generate_customers(pilot.parse_states(states))  # Validate all inputs before opening/creating the database.
        with closing(pilot.open_database(args.database)) as con:
            report = run_batch(con, capture)
        pilot.write_report(report_path, report)
        print(json.dumps(report, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print(f"scale pilot: {error}; completed references may remain, rerun the same snapshot to resume", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
