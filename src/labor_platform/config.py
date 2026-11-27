"""Central configuration. Everything can be overridden with environment variables."""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("DATA_DIR", PROJECT_ROOT / "data"))
RAW_DIR = Path(os.environ.get("RAW_DIR", DATA_DIR / "raw"))
QUARANTINE_DIR = Path(os.environ.get("QUARANTINE_DIR", DATA_DIR / "quarantine"))
SQL_DIR = PROJECT_ROOT / "sql"

UNEMPLOYMENT_FILE = "unemployment.csv"
SECTOR_FILE = "employment_by_sector.csv"
SOURCE_FILE = "source.json"


def database_url() -> str:
    """SQLite by default (zero setup). Set DATABASE_URL for PostgreSQL, e.g.
    postgresql://labor:labor@localhost:5432/labor
    """
    default = f"sqlite:///{DATA_DIR / 'labor.db'}"
    return os.environ.get("DATABASE_URL", default)
