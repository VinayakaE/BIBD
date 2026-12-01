-- Layers of the warehouse (same idea as PSA -> DWH -> Data Mart)
CREATE SCHEMA IF NOT EXISTS psa;   -- persistent staging area: data exactly as delivered (all text)
CREATE SCHEMA IF NOT EXISTS dwh;   -- cleaned star schema (dimensions + facts)
CREATE SCHEMA IF NOT EXISTS mart;  -- KPI views the dashboard reads
CREATE SCHEMA IF NOT EXISTS ops;   -- pipeline run log and data-quality results

-- One row per pipeline run (collector, timetable load, maintenance)
CREATE TABLE IF NOT EXISTS ops.etl_log (
    run_id        bigserial PRIMARY KEY,
    job           text        NOT NULL,
    started_at    timestamptz NOT NULL,
    finished_at   timestamptz NOT NULL DEFAULT now(),
    status        text        NOT NULL CHECK (status IN ('ok', 'skipped', 'error')),
    snapshot_utc  timestamptz,          -- realtime: timestamp in the feed header
    details       jsonb                 -- row counts, messages
);
CREATE INDEX IF NOT EXISTS etl_log_job_time ON ops.etl_log (job, started_at);

-- One row per quality check per maintenance run
CREATE TABLE IF NOT EXISTS ops.quality_result (
    checked_at   timestamptz NOT NULL DEFAULT now(),
    check_name   text        NOT NULL,
    severity     text        NOT NULL,   -- 'error' fails the maintenance job, 'warning' is only logged
    failed_rows  bigint      NOT NULL,
    description  text
);
