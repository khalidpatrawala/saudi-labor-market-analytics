"""Load step: build dimensions and fact tables (full refresh inside one transaction)."""
from __future__ import annotations

import pandas as pd

from . import config
from .db import Database

NATIONALITIES = ["Saudi", "Non-Saudi"]
GENDERS = ["Male", "Female"]


def create_schema(db: Database) -> None:
    db.run_script((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    db.conn.commit()


def _ids(values) -> dict:
    return {v: i for i, v in enumerate(sorted(set(values)), start=1)}


def load_star_schema(db: Database, unemployment: pd.DataFrame, sector: pd.DataFrame) -> tuple[int, int]:
    period_pairs = sorted(
        {(int(y), int(q)) for y, q in zip(unemployment["year"], unemployment["quarter"])}
        | {(int(y), int(q)) for y, q in zip(sector["year"], sector["quarter"])}
    )
    regions = _ids(unemployment["region"])
    sectors = _ids(sector["sector"])
    nat_ids = {n: i for i, n in enumerate(NATIONALITIES, start=1)}
    gen_ids = {g: i for i, g in enumerate(GENDERS, start=1)}

    with db.transaction():
        for table in ("fact_labor_force", "fact_employment_sector", "dim_period", "dim_region",
                      "dim_sector", "dim_nationality", "dim_gender"):
            db.execute(f"DELETE FROM {table}")
        db.executemany(
            "INSERT INTO dim_period VALUES (?, ?, ?, ?, ?)",
            [(y * 10 + q, y, q, f"{y} Q{q}", f"{y}-{(q - 1) * 3 + 1:02d}-01") for y, q in period_pairs],
        )
        db.executemany("INSERT INTO dim_region VALUES (?, ?)", [(i, n) for n, i in regions.items()])
        db.executemany("INSERT INTO dim_sector VALUES (?, ?)", [(i, n) for n, i in sectors.items()])
        db.executemany("INSERT INTO dim_nationality VALUES (?, ?)", [(i, n) for n, i in nat_ids.items()])
        db.executemany("INSERT INTO dim_gender VALUES (?, ?)", [(i, n) for n, i in gen_ids.items()])
        n1 = db.executemany(
            "INSERT INTO fact_labor_force VALUES (?, ?, ?, ?, ?, ?)",
            [
                (int(r.year) * 10 + int(r.quarter), regions[r.region], nat_ids[r.nationality],
                 gen_ids[r.gender], int(r.labor_force), int(r.unemployed))
                for r in unemployment.itertuples(index=False)
            ],
        )
        n2 = db.executemany(
            "INSERT INTO fact_employment_sector VALUES (?, ?, ?, ?)",
            [
                (int(r.year) * 10 + int(r.quarter), sectors[r.sector], nat_ids[r.nationality], int(r.employed))
                for r in sector.itertuples(index=False)
            ],
        )
    return n1, n2
