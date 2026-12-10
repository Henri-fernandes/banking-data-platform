"""Local customer/UF pilot; no credentials or remote database connection."""
from __future__ import annotations

import argparse
import base64
from contextlib import closing
from datetime import date, datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import sys
import zlib
from urllib.request import Request, urlopen

import customer_contract as customer
from customer_contract import write_report

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 256 * 1024
DDL = ROOT / "sql/local/002_customer_geography.sql"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def utc(value=None):
    stamp = datetime.now(timezone.utc) if value is None else datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("capture timestamp must include timezone")
    return stamp.astimezone(timezone.utc).isoformat()


def load_contract(name):
    payload = (ROOT / "metadata" / name).read_bytes()
    data = json.loads(payload)
    if data["version"] != 1:
        raise ValueError("unsupported geography contract version")
    return data, dict(contract_id=data["contract_id"], version=data["version"], sha256=digest(payload))


STATE_CONTRACT, state_manifest = load_contract("ibge_states.v1.json")
RELATION_CONTRACT, relation_manifest = load_contract("customer_geography.v1.json")
if (RELATION_CONTRACT["customer_contract"] != customer.CONTRACT["source_name"]
        or RELATION_CONTRACT["state_contract"] != STATE_CONTRACT["source_name"]
        or RELATION_CONTRACT["join_key"] != "state_code"
        or RELATION_CONTRACT["publication_policy"] != "all_or_nothing_per_reference"
        or RELATION_CONTRACT["unknown_state"] != "reject_release"
        or RELATION_CONTRACT["stale_customer_revision"] != "reject_new_release"
        or RELATION_CONTRACT["grain"] != ["release_id", "customer_id"]
        or STATE_CONTRACT["primary_key"] != ["state_id"]
        or STATE_CONTRACT["unique"] != ["state_code"]
        or STATE_CONTRACT["publication_policy"] != "all_or_nothing_per_artifact"
        or [f["name"] for f in STATE_CONTRACT["fields"]] != ["state_id", "state_code", "state_name", "region_id", "region_name"]):
    raise ValueError("unsupported geography relationship contract")
MANIFEST = canonical([dict(contract_id=customer.CONTRACT["contract_id"], version=customer.CONTRACT["version"],
                           sha256=customer.CONTRACT_SHA256), state_manifest, relation_manifest])
BUNDLE_HASH = digest(MANIFEST.encode())
PIPELINE_ID = "synthetic.customer_geography.v1"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse_states(payload):
    try:
        items = json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)
        if not isinstance(items, list) or len(items) != STATE_CONTRACT["expected_rows"]:
            raise ValueError("unexpected number of states")
        rows, ids, codes, regions = [], set(), set(), {}
        for item in items:
            values = []
            for field in STATE_CONTRACT["fields"]:
                value = item
                for key in field["path"]:
                    value = value[key]
                if field["type"] == "integer":
                    valid = type(value) is int and value >= field["minimum"]
                elif field["type"] == "string":
                    valid = isinstance(value, str) and bool(value.strip())
                    if valid and "pattern" in field:
                        valid = re.fullmatch(field["pattern"], value) is not None
                else:
                    raise ValueError("unsupported state field type")
                if not valid:
                    raise ValueError("state field violates contract")
                values.append(value)
            state_id, code, _, region_id, region_name = values
            if state_id in ids or code in codes:
                raise ValueError("duplicate state ID or code")
            if region_id in regions and regions[region_id] != region_name:
                raise ValueError("inconsistent region name")
            ids.add(state_id)
            codes.add(code)
            regions[region_id] = region_name
            rows.append(tuple(values))
        if len(regions) != STATE_CONTRACT["expected_regions"]:
            raise ValueError("unexpected number of regions")
        return sorted(rows)
    except (UnicodeError, KeyError, TypeError) as error:
        raise ValueError("invalid state JSON structure") from error


def make_capture(payload, captured_at=None, encoding="identity"):
    return dict(format_version=1, source_url=STATE_CONTRACT["source_url"], captured_at=utc(captured_at),
                content_encoding=encoding, sha256=digest(payload), payload_base64=base64.b64encode(payload).decode("ascii"))


def capture_payload(capture):
    if (capture["format_version"] != 1 or capture["source_url"] != STATE_CONTRACT["source_url"]
            or capture["content_encoding"] not in ("identity", "gzip")):
        raise ValueError("unsupported capture manifest")
    utc(capture["captured_at"])
    payload = base64.b64decode(capture["payload_base64"], validate=True)
    if len(payload) > MAX_BYTES or digest(payload) != capture["sha256"]:
        raise ValueError("capture size or checksum mismatch")
    return payload


def read_json_file(path):
    with path.open("rb") as stream:
        encoded = stream.read(MAX_BYTES * 2 + 1)
    if len(encoded) > MAX_BYTES * 2:
        raise ValueError("local JSON exceeds byte limit")
    return json.loads(encoded)


def fetch_states():
    request = Request(STATE_CONTRACT["source_url"], headers={"Accept": "application/json", "Accept-Encoding": "identity",
                                                          "User-Agent": "banking-data-platform-local-pilot/1"})
    with urlopen(request, timeout=20) as response:
        if response.status != 200 or response.geturl() != STATE_CONTRACT["source_url"]:
            raise ValueError("unexpected source response or redirect")
        payload = response.read(MAX_BYTES + 1)
        encoding = response.headers.get("Content-Encoding", "identity").lower()
        if len(payload) > MAX_BYTES:
            raise ValueError("state response exceeds byte limit")
        if encoding == "gzip":
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(payload)) as archive:
                    payload = archive.read(MAX_BYTES + 1)
            except (OSError, EOFError, zlib.error) as error:
                raise ValueError("invalid gzip transport") from error
        if encoding not in ("identity", "gzip") or len(payload) > MAX_BYTES:
            raise ValueError("unsupported encoding or decoded byte limit exceeded")
    return make_capture(payload, encoding=encoding)


def schema(con):
    return [tuple(row) for row in con.execute("SELECT name,type,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY name")]


def open_database(path):
    if path.is_symlink():
        raise ValueError("database destination must not be a symlink")
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        existing = schema(con)
        app, version = con.execute("PRAGMA application_id").fetchone()[0], con.execute("PRAGMA user_version").fetchone()[0]
        if not existing and app == 0 and version == 0:
            con.executescript(DDL.read_text(encoding="utf-8"))
        elif app != 1111773255 or version != 1:
            raise ValueError("existing database is not geography pilot v1")
        with closing(sqlite3.connect(":memory:")) as reference:
            reference.executescript(DDL.read_text(encoding="utf-8"))
            if schema(con) != schema(reference):
                raise ValueError("existing pilot schema differs from versioned DDL")
        return con
    except BaseException:
        con.close()
        raise


def artifact_identity(source, reference, payload):
    return digest(canonical([source, reference, digest(payload)]).encode())


def parsed(kind, payload):
    try:
        if kind == "states":
            return parse_states(payload), None
        if kind == "customers":
            return [(index, *row) for index, row in enumerate(customer.parse_customers(payload), 1)], None
        raise ValueError("unknown artifact kind")
    except ValueError as error:
        return [], str(error)


def verify_artifact(con, identity, kind):
    row = con.execute("SELECT * FROM raw_artifact WHERE artifact_id=?", (identity,)).fetchone()
    if row is None:
        raise ValueError("artifact not found")
    row = dict(row)
    source = STATE_CONTRACT["source_name"] if kind == "states" else customer.CONTRACT["source_name"]
    url = STATE_CONTRACT["source_url"] if kind == "states" else None
    records, error = parsed(kind, row["payload"])
    expected_status = "rejected" if error else "published"
    if (row["source_name"] != source or row["source_url"] != url or digest(row["payload"]) != row["sha256"]
            or len(row["payload"]) != row["byte_count"] or row["artifact_id"] != artifact_identity(source, row["reference_date"], row["payload"])
            or (row["status"], row["row_count"], row["error_message"]) != (expected_status, len(records), error)
            or (kind == "states" and row["reference_date"] != utc(row["captured_at"])[:10])):
        raise ValueError("stored artifact metadata differs from original bytes")
    statement = ("SELECT state_id,state_code,state_name,region_id,region_name FROM bronze_state_reference WHERE artifact_id=? ORDER BY state_id"
                 if kind == "states" else "SELECT row_number,customer_id,customer_type,state_code FROM bronze_customer_reference WHERE artifact_id=? ORDER BY row_number")
    if [tuple(r) for r in con.execute(statement, (identity,))] != records:
        raise ValueError("stored Bronze differs from original bytes")
    return row, records


def ingest(con, kind, payload, reference_date, captured_at=None):
    if kind not in ("states", "customers") or date.fromisoformat(reference_date).isoformat() != reference_date:
        raise ValueError("invalid artifact kind or reference date")
    captured_at = utc(captured_at)
    if kind == "states" and reference_date != captured_at[:10]:
        raise ValueError("state reference must equal UTC capture date")
    source = STATE_CONTRACT["source_name"] if kind == "states" else customer.CONTRACT["source_name"]
    identity = artifact_identity(source, reference_date, payload)
    rows, error = parsed(kind, payload)
    with con:
        con.execute("BEGIN IMMEDIATE")
        if not con.execute("SELECT 1 FROM raw_artifact WHERE artifact_id=?", (identity,)).fetchone():
            revision = con.execute("SELECT coalesce(max(revision),0)+1 FROM raw_artifact WHERE source_name=? AND reference_date=?", (source, reference_date)).fetchone()[0]
            con.execute("INSERT INTO raw_artifact VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (identity, source, reference_date, revision, digest(payload), len(payload), payload, captured_at,
                         "rejected" if error else "published", len(rows), error, STATE_CONTRACT["source_url"] if kind == "states" else None))
            statement = "INSERT INTO bronze_state_reference VALUES (?,?,?,?,?,?)" if kind == "states" else "INSERT INTO bronze_customer_reference VALUES (?,?,?,?,?)"
            con.executemany(statement, [(identity, *row) for row in rows])
        stored, _ = verify_artifact(con, identity, kind)
    return {key: stored[key] for key in ("artifact_id", "reference_date", "revision", "captured_at", "status", "row_count", "error_message")}


def publish(con, customer_id, state_id):
    with con:
        con.execute("BEGIN IMMEDIATE")
        raw_customer, customers = verify_artifact(con, customer_id, "customers")
        raw_state, states = verify_artifact(con, state_id, "states")
        identity = digest(canonical([raw_customer["source_name"], raw_customer["reference_date"], customer_id, state_id, BUNDLE_HASH]).encode())
        result = dict(status="rejected", reason=None, release_id=None, revision=None, reused=False,
                      silver_candidate_rows=len(customers), silver_published_rows=0, silver_withheld_rows=len(customers))
        if raw_customer["status"] != "published" or raw_state["status"] != "published":
            result["reason"] = "one or both source artifacts were rejected"
            return result
        if {row[-1] for row in customers} - {row[1] for row in states}:
            result["reason"] = "customer state_code missing from selected snapshot"
            return result
        existing = con.execute("SELECT * FROM dataset_release WHERE release_id=?", (identity,)).fetchone()
        latest = con.execute("SELECT coalesce(max(a.revision),0) FROM dataset_release r JOIN raw_artifact a ON a.artifact_id=r.customer_artifact_id WHERE r.reference_date=?", (raw_customer["reference_date"],)).fetchone()[0]
        if not existing and raw_customer["revision"] < latest:
            result["reason"] = "obsolete customer revision cannot create a new release"
            return result
        revision = existing["revision"] if existing else con.execute("SELECT coalesce(max(revision),0)+1 FROM dataset_release WHERE reference_date=?", (raw_customer["reference_date"],)).fetchone()[0]
        if not existing:
            con.execute("INSERT INTO dataset_release VALUES (?,?,?,?,?,?,?,?)", (identity, raw_customer["reference_date"], revision, customer_id, state_id, BUNDLE_HASH, MANIFEST, utc()))
        stored = con.execute("SELECT * FROM dataset_release WHERE release_id=?", (identity,)).fetchone()
        if stored is None or any(stored[key] != value for key, value in dict(
                reference_date=raw_customer["reference_date"], revision=revision,
                customer_artifact_id=customer_id, state_artifact_id=state_id,
                contract_manifest=MANIFEST, contract_bundle_sha256=BUNDLE_HASH).items()):
            raise ValueError("stored release metadata differs from validated artifacts")
        utc(stored["published_at"])
        states_by_code = {row[1]: row for row in states}
        expected = []
        for row in customers:
            state = states_by_code[row[-1]]
            expected.append((identity, raw_customer["reference_date"], revision, *row[1:], state[0], *state[2:], customer_id, state_id))
        actual = [tuple(row) for row in con.execute("SELECT * FROM silver_customer_geography WHERE release_id=? ORDER BY customer_id", (identity,))]
        if actual != sorted(expected, key=lambda row: row[3]):
            raise ValueError("Silver content differs from validated relationship")
        result.update(status="published", release_id=identity, revision=revision, reused=existing is not None,
                      silver_published_rows=len(customers), silver_withheld_rows=0)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT / "artifacts/customer_geography_pilot.sqlite3")
    parser.add_argument("--customers", type=Path, default=ROOT / "fixtures/customer_reference/2026-01-31_v2.csv")
    parser.add_argument("--reference-date", default="2026-01-31")
    parser.add_argument("--states-snapshot", type=Path, default=ROOT / "artifacts/ibge_states_capture.json")
    parser.add_argument("--refresh-states", action="store_true")
    args = parser.parse_args(argv)
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve() or bootstrap.run(ROOT, "check"):
        return 1
    try:
        report_path = args.database.with_suffix(".quality.json")
        if len({p.resolve() for p in (args.database, args.customers, args.states_snapshot, report_path)}) != 4:
            raise ValueError("database, inputs and report paths must be distinct")
        if report_path.exists():
            previous = read_json_file(report_path)
            if not isinstance(previous, dict) or previous.get("pipeline_id") != PIPELINE_ID:
                raise ValueError("existing report belongs to another application")
        customers = args.customers.read_bytes()
        existing_capture = read_json_file(args.states_snapshot) if args.states_snapshot.exists() else None
        if existing_capture is not None:
            capture_payload(existing_capture)
        fresh = args.refresh_states or not args.states_snapshot.exists()
        capture = fetch_states() if fresh else existing_capture
        states = capture_payload(capture)
        with closing(open_database(args.database)) as con:
            state = ingest(con, "states", states, utc(capture["captured_at"])[:10], capture["captured_at"])
            if fresh and state["status"] == "published":
                write_report(args.states_snapshot, capture)
            client = ingest(con, "customers", customers, args.reference_date)
            publication = publish(con, client["artifact_id"], state["artifact_id"])
            latest = con.execute("SELECT release_id,revision FROM dataset_release WHERE reference_date=? ORDER BY revision DESC LIMIT 1", (args.reference_date,)).fetchone()
            current_rows = [dict(r) for r in con.execute("SELECT * FROM silver_customer_geography WHERE release_id=? ORDER BY customer_id", (latest["release_id"] if latest else "",))]
            report = dict(pipeline_id=PIPELINE_ID, capture_mode="network" if fresh else "cached", state_artifact=state, customer_artifact=client,
                          customer_quality=customer.quality_report(customers, client["status"], client["row_count"]),
                          publication=publication, contract_bundle_sha256=BUNDLE_HASH,
                          latest_release=dict(release_id=latest["release_id"] if latest else None, revision=latest["revision"] if latest else None, current_rows=len(current_rows)),
                          historical_rows=con.execute("SELECT count(*) FROM silver_customer_geography").fetchone()[0], current_customers=current_rows)
        write_report(report_path, report)
        print(json.dumps(report, ensure_ascii=True, sort_keys=True))
        return 0 if publication["status"] == "published" else 1
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print(f"geography pilot: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
