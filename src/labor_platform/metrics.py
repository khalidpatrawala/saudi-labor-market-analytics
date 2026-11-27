"""Print MEASURED numbers about your own run, so every number you put on a resume is true."""
from __future__ import annotations

from .analytics import load_queries
from .db import Database


def collect(db: Database) -> dict:
    count = lambda t: int(db.scalar(f"SELECT COUNT(*) FROM {t}") or 0)  # noqa: E731
    run = db.query_df("SELECT * FROM pipeline_runs WHERE status = 'SUCCESS' ORDER BY finished_at DESC")
    last = run.iloc[0].to_dict() if not run.empty else {}
    run_id = last.get("run_id")
    dq = db.query_df("SELECT status FROM data_quality_report WHERE run_id = :r", {"r": run_id}) if run_id else None
    fm = db.query_df("SELECT * FROM forecast_metrics WHERE run_id = :r", {"r": run_id}) if run_id else None
    return {
        "rows_fact_labor_force": count("fact_labor_force"),
        "rows_fact_employment_sector": count("fact_employment_sector"),
        "rows_quarantined_last_run": last.get("rows_quarantined"),
        "quarters_covered": count("dim_period"),
        "regions": count("dim_region"),
        "sectors": count("dim_sector"),
        "analytical_sql_queries": len(load_queries()),
        "data_quality_checks_last_run": 0 if dq is None else len(dq),
        "data_quality_checks_passed_last_run": 0 if dq is None else int((dq["status"] == "PASS").sum()),
        "forecast_metrics": [] if fm is None else fm.round(3).to_dict(orient="records"),
        "data_is_synthetic": bool(last.get("is_synthetic", 1)),
    }


def print_report(db: Database) -> None:
    m = collect(db)
    print("\nMeasured project numbers (quote only these):")
    for key, value in m.items():
        if key != "forecast_metrics":
            print(f"  {key:38s} {value}")
    print("  forecast hold-out MAE (percentage points; lower is better):")
    for r in m["forecast_metrics"]:
        print(f"    {r['nationality']:10s} model={r['mae_model']}  naive={r['mae_naive']}  seasonal_naive={r['mae_seasonal_naive']}")
    if m["data_is_synthetic"]:
        print("\n  NOTE: the data is SYNTHETIC. Replace it with real data before quoting any findings.")
