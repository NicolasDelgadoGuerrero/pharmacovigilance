-- Active: 1797882975680@@127.0.0.1@5432@openfda_db
CREATE TABLE faers_raw (
    id BIGSERIAL PRIMARY KEY,

    safetyreportid TEXT,

    receivedate VARCHAR(8),

    extraction_date TIMESTAMPTZ
        DEFAULT CURRENT_TIMESTAMP,

    raw_json JSONB NOT NULL
);

CREATE UNIQUE INDEX idx_faers_report_version
ON faers_raw (
    safetyreportid,
    (raw_json->>'safetyreportversion')
)
WHERE safetyreportid IS NOT NULL;