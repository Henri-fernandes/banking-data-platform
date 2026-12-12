-- DATA-011: run one SELECT at a time with an authorized identity.
-- Parameters are values; customer_id does not define an access policy.

-- Q1: reference volumes; the same 300 customers appear in three references.
SELECT reference_date, COUNT(*) AS record_count,
       COUNT(DISTINCT customer_id) AS distinct_customers,
       COUNT(DISTINCT state_code) AS represented_states
FROM workspace.bdp_customer_scale.silver_customer_geography
GROUP BY reference_date
ORDER BY reference_date;

-- Q2: bind customer_id, for example DEMO-001; do not interpolate SQL text.
SELECT reference_date, revision, customer_id, customer_type,
       state_code, state_name, region_name, release_id
FROM workspace.bdp_customer_scale.silver_customer_geography
WHERE customer_id = :customer_id
ORDER BY reference_date, revision;

-- Q3: artifact lineage; state capture time differs from customer reference.
SELECT r.reference_date, r.revision, r.release_id,
       c.artifact_id AS customer_artifact_id, c.sha256 AS customer_sha256,
       c.row_count AS customer_rows,
       s.artifact_id AS state_artifact_id, s.sha256 AS state_sha256,
       s.reference_date AS state_reference_date,
       s.captured_at AS state_captured_at, s.source_url AS state_source_url
FROM workspace.bdp_customer_scale.dataset_release r
JOIN workspace.bdp_customer_scale.raw_artifact c ON c.artifact_id = r.customer_artifact_id
JOIN workspace.bdp_customer_scale.raw_artifact s ON s.artifact_id = r.state_artifact_id
ORDER BY r.reference_date, r.revision;

-- Q4: total physical table rows and published view rows.
SELECT 'raw_artifact' AS object_name, COUNT(*) AS row_count
FROM workspace.bdp_customer_scale.raw_artifact
UNION ALL
SELECT 'bronze_state_reference', COUNT(*)
FROM workspace.bdp_customer_scale.bronze_state_reference
UNION ALL
SELECT 'bronze_customer_reference', COUNT(*)
FROM workspace.bdp_customer_scale.bronze_customer_reference
UNION ALL
SELECT 'dataset_release', COUNT(*)
FROM workspace.bdp_customer_scale.dataset_release
UNION ALL
SELECT 'silver_customer_geography', COUNT(*)
FROM workspace.bdp_customer_scale.silver_customer_geography
ORDER BY object_name;
