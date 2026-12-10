BEGIN IMMEDIATE;
CREATE TABLE raw_artifact (
    artifact_id TEXT PRIMARY KEY NOT NULL,
    source_name TEXT NOT NULL,
    reference_date TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
    byte_count INTEGER NOT NULL CHECK (byte_count >= 0),
    payload BLOB NOT NULL CHECK (length(payload) = byte_count),
    captured_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('published', 'rejected')),
    row_count INTEGER NOT NULL CHECK (row_count >= 0),
    error_message TEXT,
    UNIQUE (source_name, reference_date, revision),
    UNIQUE (source_name, reference_date, sha256),
    CHECK ((status = 'published' AND error_message IS NULL)
        OR (status = 'rejected' AND error_message IS NOT NULL))
);
CREATE TABLE bronze_customer_reference (
    artifact_id TEXT NOT NULL REFERENCES raw_artifact(artifact_id),
    row_number INTEGER NOT NULL CHECK (row_number > 0),
    customer_id TEXT NOT NULL,
    customer_type TEXT NOT NULL CHECK (customer_type IN ('PF', 'PJ')),
    state_code TEXT NOT NULL CHECK (length(state_code) = 2),
    PRIMARY KEY (artifact_id, customer_id),
    UNIQUE (artifact_id, row_number)
);
CREATE VIEW bronze_customer_current AS
SELECT b.*, a.source_name, a.reference_date, a.revision
FROM bronze_customer_reference b
JOIN raw_artifact a ON a.artifact_id = b.artifact_id
WHERE a.status = 'published' AND a.revision = (
    SELECT max(p.revision) FROM raw_artifact p
    WHERE p.source_name = a.source_name
      AND p.reference_date = a.reference_date AND p.status = 'published'
);
PRAGMA user_version = 1;
COMMIT;
