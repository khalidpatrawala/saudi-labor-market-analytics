"""Orchestrates the full ETL run: extract -> transform -> validate -> load -> forecast."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config, sample_data
from .db import Database
from .extract import extract
from .forecast import build_forecast
from .load import create_schema, load_star_schema
from .quality import validate_sector, validate_unemployment
from .transform import transform_sector, transform_unemployment

log = logging.getLogger("labor_platform")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run(raw_dir: Path | None = None, db_url: str | None = None, with_forecast: bool = True,
        sample_if_missing: bool = False) -> dict:
    raw_dir = Path(raw_dir or config.RAW_DIR)
    if sample_if_missing and not (raw_dir / config.UNEMPLOYMENT_FILE).exists():
        log.info("No input files found - generating SYNTHETIC sample data in %s", raw_dir)
        sample_data.generate(raw_dir)

    run_id = uuid.uuid4().hex[:12]
    started = _now()
    db = Database(db_url or config.database_url()).connect()
    try:
        create_schema(db)
        log.info("[1/5] Extract from %s", raw_dir)
        raw_u, raw_s, source = extract(raw_dir)

        log.info("[2/5] Transform")
        df_u, df_s = transform_unemployment(raw_u), transform_sector(raw_s)

        log.info("[3/5] Validate")
        clean_u, quar_u, checks_u = validate_unemployment(df_u)
        clean_s, quar_s, checks_s = validate_sector(df_s)
        checks = checks_u + checks_s
        quarantined = len(quar_u) + len(quar_s)
        config.QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
        if len(quar_u):
            quar_u.to_csv(config.QUARANTINE_DIR / f"unemployment_{run_id}.csv", index=False)
        if len(quar_s):
            quar_s.to_csv(config.QUARANTINE_DIR / f"employment_by_sector_{run_id}.csv", index=False)

        with db.transaction():
            db.executemany(
                "INSERT INTO data_quality_report VALUES (?, ?, ?, ?, ?, ?)",
                [(run_id, c.dataset, c.check_name, c.status, c.failed_rows, c.detail) for c in checks],
            )
        if clean_u.empty or clean_s.empty:
            raise RuntimeError("Validation left no valid rows - nothing to load. See data_quality_report.")

        log.info("[4/5] Load star schema (%d + %d rows, %d quarantined)", len(clean_u), len(clean_s), quarantined)
        n_u, n_s = load_star_schema(db, clean_u, clean_s)

        if with_forecast:
            log.info("[5/5] Forecast")
            build_forecast(db, run_id)

        with db.transaction():
            db.execute("DELETE FROM meta")
            db.executemany("INSERT INTO meta VALUES (?, ?)", [
                ("source", source.get("source", "unknown")),
                ("is_synthetic", "1" if source.get("is_synthetic") else "0"),
                ("last_run_id", run_id),
            ])
            db.execute(
                "INSERT INTO pipeline_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, started, _now(), "SUCCESS", n_u, n_s, quarantined,
                 1 if source.get("is_synthetic") else 0, source.get("source")),
            )
        summary = {"run_id": run_id, "rows_labor_force": n_u, "rows_sector": n_s, "rows_quarantined": quarantined,
                   "checks_total": len(checks), "checks_passed": sum(c.status == "PASS" for c in checks),
                   "is_synthetic": bool(source.get("is_synthetic"))}
        log.info("Done: %s", summary)
        return summary
    except Exception:
        try:
            db.conn.rollback()
            with db.transaction():
                db.execute("INSERT INTO pipeline_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (run_id, started, _now(), "FAILED", None, None, None, 0, None))
        except Exception:  # never hide the original error
            pass
        raise
    finally:
        db.close()
