"""REST API over the analytics tables.

Run:  uvicorn labor_platform.api:app --reload      then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import pandas as pd
from fastapi import FastAPI, HTTPException, Query

from . import __version__, config
from .analytics import kpis, load_queries, run_query
from .db import Database

app = FastAPI(
    title="Saudi Labor Market Analytics API",
    version=__version__,
    description="Read-only API over the star schema. Data may be SYNTHETIC - check GET /meta.",
)


def _records(df: pd.DataFrame) -> list[dict]:
    return df.astype(object).where(pd.notna(df), None).to_dict(orient="records")


def _query(name: str, params=None) -> list[dict]:
    try:
        with Database(config.database_url()) as db:
            return _records(run_query(db, name, params))
    except Exception as exc:  # e.g. tables missing because the pipeline has not been run
        raise HTTPException(status_code=503, detail=f"Database not ready - run the pipeline first. ({exc})")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/meta")
def meta() -> dict:
    try:
        with Database(config.database_url()) as db:
            rows = db.query_df("SELECT meta_key, meta_value FROM meta")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database not ready - run the pipeline first. ({exc})")
    return dict(zip(rows["meta_key"], rows["meta_value"]))


@app.get("/kpis")
def get_kpis() -> dict:
    try:
        with Database(config.database_url()) as db:
            return kpis(db)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database not ready - run the pipeline first. ({exc})")


@app.get("/unemployment/trend")
def unemployment_trend(nationality: str | None = Query(None, description="Saudi or Non-Saudi")) -> list[dict]:
    rows = _query("unemployment_trend")
    if nationality:
        rows = [r for r in rows if r["nationality"].lower() == nationality.lower()]
        if not rows:
            raise HTTPException(status_code=404, detail="Unknown nationality. Use Saudi or Non-Saudi.")
    return rows


@app.get("/regions/ranking")
def regions_ranking() -> list[dict]:
    return _query("region_ranking_latest")


@app.get("/sectors/share")
def sectors_share() -> list[dict]:
    return _query("sector_share_latest")


@app.get("/sectors/saudization")
def sectors_saudization() -> list[dict]:
    return _query("sector_saudization_latest")


@app.get("/forecast")
def forecast() -> list[dict]:
    try:
        with Database(config.database_url()) as db:
            df = db.query_df("SELECT nationality, period_label, predicted_rate, model_name "
                             "FROM forecast_unemployment ORDER BY nationality, period_id")
            return _records(df.round(2))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database not ready - run the pipeline first. ({exc})")


@app.get("/queries")
def queries() -> list[str]:
    """Names of the analytical SQL queries available in sql/analysis_queries.sql."""
    return sorted(load_queries())
