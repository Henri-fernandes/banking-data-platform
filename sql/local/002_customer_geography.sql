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
    source_url TEXT,
    UNIQUE (source_name, reference_date, revision),
    UNIQUE (source_name, reference_date, sha256),
    CHECK ((status = 'published' AND error_message IS NULL)
        OR (status = 'rejected' AND error_message IS NOT NULL))
);
CREATE TABLE bronze_state_reference (
    artifact_id TEXT NOT NULL REFERENCES raw_artifact(artifact_id),
    state_id INTEGER NOT NULL CHECK (state_id > 0),
    state_code TEXT NOT NULL CHECK (length(state_code) = 2),
    state_name TEXT NOT NULL,
    region_id INTEGER NOT NULL CHECK (region_id > 0),
    region_name TEXT NOT NULL,
    PRIMARY KEY (artifact_id, state_id),
    UNIQUE (artifact_id, state_code)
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
CREATE TABLE dataset_release (
    release_id TEXT PRIMARY KEY NOT NULL,
    reference_date TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    customer_artifact_id TEXT NOT NULL REFERENCES raw_artifact(artifact_id),
    state_artifact_id TEXT NOT NULL REFERENCES raw_artifact(artifact_id),
    contract_bundle_sha256 TEXT NOT NULL CHECK (length(contract_bundle_sha256) = 64),
    contract_manifest TEXT NOT NULL,
    published_at TEXT NOT NULL,
    UNIQUE (reference_date, revision)
);
CREATE VIEW silver_customer_geography AS
SELECT r.release_id, r.reference_date, r.revision, c.customer_id,
       c.customer_type, c.state_code, s.state_id, s.state_name,
       s.region_id, s.region_name, r.customer_artifact_id, r.state_artifact_id
FROM dataset_release r
JOIN bronze_customer_reference c ON c.artifact_id = r.customer_artifact_id
JOIN bronze_state_reference s ON s.artifact_id = r.state_artifact_id
    AND s.state_code = c.state_code;
PRAGMA application_id = 1111773255;
PRAGMA user_version = 1;
COMMIT;
