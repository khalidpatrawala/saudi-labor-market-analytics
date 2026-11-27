"""Extract step: read raw CSV files (and optionally download them)."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pandas as pd

from . import config


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing input file: {path}. Run `python -m labor_platform sample` to create "
            "synthetic sample data, or place your own CSVs there (see docs/RUN_GUIDE.md)."
        )
    return pd.read_csv(path, dtype=str, keep_default_na=True)


def read_source(raw_dir: Path) -> dict:
    """source.json describes where the data came from (shown on the dashboard)."""
    path = raw_dir / config.SOURCE_FILE
    if path.exists():
        return json.loads(path.read_text())
    return {"source": "User-supplied data (no source.json found)", "is_synthetic": False}


def extract(raw_dir: Path | None = None):
    raw_dir = Path(raw_dir or config.RAW_DIR)
    unemployment = read_csv(raw_dir / config.UNEMPLOYMENT_FILE)
    sector = read_csv(raw_dir / config.SECTOR_FILE)
    return unemployment, sector, read_source(raw_dir)


def download(url: str, destination: Path, timeout: int = 60) -> Path:
    """Download a file (e.g. a CSV you exported from an official portal).

    Only use sources whose terms allow it. Not used by the default pipeline.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310
        destination.write_bytes(response.read())
    return destination
