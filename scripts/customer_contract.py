"""Restricted contract and quality reports for the existing synthetic CSV fixture."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile

CONTRACT_PATH = Path(__file__).resolve().parents[1] / "metadata/customer_reference.v1.json"


def read_contract(path: Path = CONTRACT_PATH):
    payload = path.read_bytes()
    data = json.loads(payload)
    try:
        if (type(data["version"]) is not int or data["version"] != 1
                or data["source_name"] != f"{data['contract_id']}.v1"
                or data["encoding"] != "utf-8-sig"
                or data["publication_policy"] != "all_or_nothing_per_artifact"
                or type(data["minimum_rows"]) is not int or data["minimum_rows"] < 1):
            raise ValueError("unsupported contract version or publication policy")
        names = []
        allowed_keys = {"name", "type", "nullable", "pattern", "allowed_values", "error"}
        for column in data["columns"]:
            if (set(column) - allowed_keys or column["type"] != "string" or column["nullable"] is not False
                    or not re.fullmatch(r"[a-z_]+", column["name"]) or not isinstance(column["error"], str) or not column["error"]
                    or ("pattern" in column) == ("allowed_values" in column)):
                raise ValueError("unsupported column contract")
            if "pattern" in column:
                re.compile(column["pattern"])
            elif not isinstance(column["allowed_values"], list) or not column["allowed_values"] or any(not isinstance(v, str) for v in column["allowed_values"]):
                raise ValueError("allowed_values must contain strings")
            names.append(column["name"])
        if not names or len(set(names)) != len(names) or len(data["primary_key"]) != 1 or data["primary_key"][0] not in names:
            raise ValueError("invalid columns or primary key")
        for name in ("encoding", "header", "empty", "width", "duplicate"):
            if not isinstance(data["messages"][name], str) or not data["messages"][name]:
                raise ValueError("contract messages must be nonempty strings")
    except (KeyError, TypeError, re.error) as error:
        raise ValueError("invalid customer contract") from error
    return data, hashlib.sha256(payload).hexdigest()


CONTRACT, CONTRACT_SHA256 = read_contract()


def assess(payload: bytes):
    """Return parsed rows or the first rejection reason, without publishing."""
    messages = CONTRACT["messages"]
    try:
        records = list(csv.reader(io.StringIO(payload.decode(CONTRACT["encoding"]), newline=""), strict=True))
    except (UnicodeError, csv.Error):
        return [], {"received_rows": None, "reason": messages["encoding"]}
    received = max(len(records) - 1, 0)
    try:
        columns = CONTRACT["columns"]
        if not records or records[0] != [c["name"] for c in columns]:
            raise ValueError(messages["header"])
        if received < CONTRACT["minimum_rows"]:
            raise ValueError(messages["empty"])
        rows, seen = [], set()
        key_index = [c["name"] for c in columns].index(CONTRACT["primary_key"][0])
        for row in records[1:]:
            if len(row) != len(columns):
                raise ValueError(messages["width"])
            for index, (value, column) in enumerate(zip(row, columns)):
                if (not value or ("pattern" in column and not re.fullmatch(column["pattern"], value))
                        or ("allowed_values" in column and value not in column["allowed_values"])):
                    raise ValueError(column["error"])
                if index == key_index and value in seen:
                    raise ValueError(messages["duplicate"])
            seen.add(row[key_index])
            rows.append(tuple(row))
        return rows, {"received_rows": received, "reason": None}
    except ValueError as error:
        return [], {"received_rows": received, "reason": str(error)}


def parse_customers(payload: bytes) -> list[tuple[str, str, str]]:
    rows, assessment = assess(payload)
    if assessment["reason"]:
        raise ValueError(assessment["reason"])
    return rows


def quality_report(payload: bytes, status: str, published_rows: int) -> dict:
    rows, assessment = assess(payload)
    rejected = assessment["reason"] is not None
    if status != ("rejected" if rejected else "published") or published_rows != (0 if rejected else len(rows)):
        raise ValueError("stored publication differs from the customer contract")
    return dict(contract_id=CONTRACT["contract_id"], contract_version=CONTRACT["version"],
                contract_sha256=CONTRACT_SHA256, status=status, published_rows=published_rows,
                rejected_rows=assessment["received_rows"] if rejected else 0, **assessment)


def write_report(path: Path, report: dict) -> None:
    """Replace a complete JSON report, keeping the old file if replacement fails."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix="." + path.name + "-", suffix=".tmp", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
