-- Star schema for the Saudi Labor Market Analytics Platform.
-- Portable SQL: runs unchanged on SQLite and PostgreSQL.

CREATE TABLE IF NOT EXISTS dim_period (
    period_id      INTEGER PRIMARY KEY,   -- year*10 + quarter, e.g. 20243 = 2024 Q3
    year           INTEGER NOT NULL,
    quarter        INTEGER NOT NULL,
    period_label   TEXT    NOT NULL,
    period_start   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_region (
    region_id      INTEGER PRIMARY KEY,
    region_name    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_sector (
    sector_id      INTEGER PRIMARY KEY,
    sector_name    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_nationality (
    nationality_id INTEGER PRIMARY KEY,
    nationality    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_gender (
    gender_id      INTEGER PRIMARY KEY,
    gender         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_labor_force (
    period_id      INTEGER NOT NULL REFERENCES dim_period(period_id),
    region_id      INTEGER NOT NULL REFERENCES dim_region(region_id),
    nationality_id INTEGER NOT NULL REFERENCES dim_nationality(nationality_id),
    gender_id      INTEGER NOT NULL REFERENCES dim_gender(gender_id),
    labor_force    INTEGER NOT NULL,
    unemployed     INTEGER NOT NULL,
    PRIMARY KEY (period_id, region_id, nationality_id, gender_id)
);

CREATE TABLE IF NOT EXISTS fact_employment_sector (
    period_id      INTEGER NOT NULL REFERENCES dim_period(period_id),
    sector_id      INTEGER NOT NULL REFERENCES dim_sector(sector_id),
    nationality_id INTEGER NOT NULL REFERENCES dim_nationality(nationality_id),
    employed       INTEGER NOT NULL,
    PRIMARY KEY (period_id, sector_id, nationality_id)
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id            TEXT PRIMARY KEY,
    started_at        TEXT NOT NULL,
    finished_at       TEXT,
    status            TEXT NOT NULL,
    rows_labor_force  INTEGER,
    rows_sector       INTEGER,
    rows_quarantined  INTEGER,
    is_synthetic      INTEGER NOT NULL,
    source            TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_report (
    run_id        TEXT NOT NULL,
    dataset       TEXT NOT NULL,
    check_name    TEXT NOT NULL,
    status        TEXT NOT NULL,
    failed_rows   INTEGER NOT NULL,
    detail        TEXT
);

CREATE TABLE IF NOT EXISTS forecast_unemployment (
    run_id          TEXT NOT NULL,
    nationality     TEXT NOT NULL,
    period_id       INTEGER NOT NULL,
    period_label    TEXT NOT NULL,
    predicted_rate  DOUBLE PRECISION NOT NULL,
    model_name      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS forecast_metrics (
    run_id             TEXT NOT NULL,
    nationality        TEXT NOT NULL,
    test_quarters      INTEGER NOT NULL,
    mae_model          DOUBLE PRECISION,
    mae_naive          DOUBLE PRECISION,
    mae_seasonal_naive DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS meta (
    meta_key   TEXT PRIMARY KEY,
    meta_value TEXT
)
