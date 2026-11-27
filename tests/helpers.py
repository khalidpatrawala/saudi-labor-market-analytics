"""Shared helpers: tiny deterministic datasets and a temporary database."""
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest import mock

import pandas as pd

from labor_platform import config
from labor_platform.pipeline import run


def write_csvs(directory: Path, unemployment_rows, sector_rows) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(unemployment_rows, columns=["year", "quarter", "region", "nationality", "gender", "labor_force", "unemployed"]
                 ).to_csv(directory / config.UNEMPLOYMENT_FILE, index=False)
    pd.DataFrame(sector_rows, columns=["year", "quarter", "sector", "nationality", "employed"]
                 ).to_csv(directory / config.SECTOR_FILE, index=False)
    return directory


def run_pipeline(raw_dir: Path, workdir: Path, with_forecast: bool = False) -> dict:
    """Run the pipeline against a temporary SQLite file; returns the summary."""
    with mock.patch.object(config, "QUARANTINE_DIR", workdir / "quarantine"):
        return run(raw_dir=raw_dir, db_url=f"sqlite:///{workdir / 'test.db'}", with_forecast=with_forecast)


class TempDir:
    def setUp(self):  # noqa: N802
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):  # noqa: N802
        self._tmp.cleanup()


# One quarter, two regions, four groups with easy-to-check rates.
TINY_UNEMPLOYMENT = [
    (2024, 1, "Riyadh", "Saudi", "Male", 1000, 100),
    (2024, 1, "Riyadh", "Saudi", "Female", 500, 100),
    (2024, 1, "Makkah", "Non-Saudi", "Male", 2000, 20),
    (2024, 1, "Makkah", "Non-Saudi", "Female", 500, 0),
]
TINY_SECTOR = [
    (2024, 1, "Construction", "Saudi", 100),
    (2024, 1, "Construction", "Non-Saudi", 300),
    (2024, 1, "Education", "Saudi", 200),
    (2024, 1, "Education", "Non-Saudi", 100),
]
