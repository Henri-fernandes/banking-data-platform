-- Prepared DATA-007 DDL; __CATALOG__ is replaced with a validated identifier.
-- No grants, external locations, key enforcement or cross-table transaction.
CREATE SCHEMA IF NOT EXISTS __CATALOG__.bdp_customer_pilot;
CREATE TABLE IF NOT EXISTS __CATALOG__.bdp_customer_pilot.raw_artifact (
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
    error_message STRING,
    source_url STRING
) USING DELTA TBLPROPERTIES ('bdp.customer_geography.version' = '1');
CREATE TABLE IF NOT EXISTS __CATALOG__.bdp_customer_pilot.bronze_state_reference (
    artifact_id STRING NOT NULL,
    state_id BIGINT NOT NULL,
    state_code STRING NOT NULL,
    state_name STRING NOT NULL,
    region_id BIGINT NOT NULL,
    region_name STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.customer_geography.version' = '1');
CREATE TABLE IF NOT EXISTS __CATALOG__.bdp_customer_pilot.bronze_customer_reference (
    artifact_id STRING NOT NULL,
    row_number BIGINT NOT NULL,
    customer_id STRING NOT NULL,
    customer_type STRING NOT NULL,
    state_code STRING NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.customer_geography.version' = '1');
CREATE TABLE IF NOT EXISTS __CATALOG__.bdp_customer_pilot.dataset_release (
    release_id STRING NOT NULL,
    reference_date DATE NOT NULL,
    revision BIGINT NOT NULL,
    customer_artifact_id STRING NOT NULL,
    state_artifact_id STRING NOT NULL,
    contract_bundle_sha256 STRING NOT NULL,
    contract_manifest STRING NOT NULL,
    published_at TIMESTAMP NOT NULL
) USING DELTA TBLPROPERTIES ('bdp.customer_geography.version' = '1');
CREATE VIEW IF NOT EXISTS __CATALOG__.bdp_customer_pilot.silver_customer_geography AS
SELECT r.release_id, r.reference_date, r.revision, c.customer_id,
       c.customer_type, c.state_code, s.state_id, s.state_name,
       s.region_id, s.region_name, r.customer_artifact_id, r.state_artifact_id
FROM __CATALOG__.bdp_customer_pilot.dataset_release r
JOIN __CATALOG__.bdp_customer_pilot.bronze_customer_reference c ON c.artifact_id = r.customer_artifact_id
JOIN __CATALOG__.bdp_customer_pilot.bronze_state_reference s ON s.artifact_id = r.state_artifact_id
    AND s.state_code = c.state_code;
