-- DATA-002: execute through the bounded fixture loader, with an existing catalog.
-- Select the intended existing catalog before running. No grants are created.
CREATE SCHEMA IF NOT EXISTS bdp_fixture;

CREATE TABLE IF NOT EXISTS bdp_fixture.raw_artifact (
    artifact_id STRING NOT NULL,
    source_name STRING NOT NULL,
    reference_date DATE NOT NULL,
    revision BIGINT NOT NULL,
    sha256 STRING NOT NULL,
    byte_count BIGINT NOT NULL,
    payload BINARY NOT NULL,
    captured_at TIMESTAMP NOT NULL,
    status STRING NOT NULL,
    row_count BIGINT NOT NULL,
    error_message STRING
) USING DELTA TBLPROPERTIES ('bdp.fixture.version' = '1');

CREATE TABLE IF NOT EXISTS bdp_fixture.bronze_customer_reference (
    artifact_id STRING NOT NULL,
    row_number BIGINT NOT NULL,
    customer_id STRING NOT NULL,
    customer_type STRING NOT NULL,
    state_code STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.fixture.version' = '1');

-- Local PK/FK enforcement is not assumed in Delta. A remote loader must
-- validate uniqueness, references, quality and publication independently.
CREATE VIEW IF NOT EXISTS bdp_fixture.bronze_customer_current AS
SELECT b.*, a.source_name, a.reference_date, a.revision
FROM bdp_fixture.bronze_customer_reference b
JOIN bdp_fixture.raw_artifact a ON a.artifact_id = b.artifact_id
WHERE a.status = 'published' AND a.revision = (
    SELECT max(p.revision) FROM bdp_fixture.raw_artifact p
    WHERE p.source_name = a.source_name
      AND p.reference_date = a.reference_date AND p.status = 'published'
);
