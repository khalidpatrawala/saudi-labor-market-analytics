"""Run the named SQL queries in sql/analysis_queries.sql."""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd

from . import config
from .db import Database


@lru_cache(maxsize=1)
def load_queries() -> dict[str, str]:
    text = (config.SQL_DIR / "analysis_queries.sql").read_text(encoding="utf-8")
    queries: dict[str, str] = {}
    for block in re.split(r"^-- name:\s*", text, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        queries[name.strip()] = body.strip().rstrip(";").strip()
    return queries


def run_query(db: Database, name: str, params=None, digits: int = 2) -> pd.DataFrame:
    queries = load_queries()
    if name not in queries:
        raise KeyError(f"Unknown query '{name}'. Available: {', '.join(sorted(queries))}")
    df = db.query_df(queries[name], params)
    return df.round(digits)


def kpis(db: Database) -> dict:
    df = run_query(db, "kpi_summary")
    if df.empty or df.iloc[0].isna().all():
        return {}
    return {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in df.iloc[0].items()}
