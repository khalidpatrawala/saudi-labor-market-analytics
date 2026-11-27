"""Transform step: standardise column names, labels and types.

Rows are NOT dropped here. Validation (quality.py) decides what is loaded and what is
quarantined, so every removed row has a recorded reason.
"""
from __future__ import annotations

import re

import pandas as pd

UNEMPLOYMENT_COLUMNS = ["year", "quarter", "region", "nationality", "gender", "labor_force", "unemployed"]
SECTOR_COLUMNS = ["year", "quarter", "sector", "nationality", "employed"]

NATIONALITY_ALIASES = {
    "saudi": "Saudi", "saudis": "Saudi",
    "non-saudi": "Non-Saudi", "non saudi": "Non-Saudi", "nonsaudi": "Non-Saudi",
    "non_saudi": "Non-Saudi", "non-saudis": "Non-Saudi",
}
GENDER_ALIASES = {"male": "Male", "m": "Male", "female": "Female", "f": "Female"}


class SchemaError(ValueError):
    """Raised when a required column is missing."""


def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") for c in out.columns]
    return out


def _clean_text(series: pd.Series, aliases: dict | None = None) -> pd.Series:
    def fix(value):
        if pd.isna(value):
            return value
        text = re.sub(r"\s+", " ", str(value)).strip()
        if aliases is not None:
            return aliases.get(text.lower(), text)
        return text

    return series.map(fix)


def _require(df: pd.DataFrame, columns: list[str], dataset: str) -> None:
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SchemaError(f"{dataset}: missing required column(s): {', '.join(missing)}")


def _numeric(df: pd.DataFrame, columns: list[str]) -> None:
    for col in columns:
        df[col] = pd.to_numeric(df[col].astype("string").str.replace(",", "", regex=False), errors="coerce")


def transform_unemployment(raw: pd.DataFrame) -> pd.DataFrame:
    df = _clean_columns(raw)
    _require(df, UNEMPLOYMENT_COLUMNS, "unemployment")
    df = df[UNEMPLOYMENT_COLUMNS].copy()
    df["region"] = _clean_text(df["region"])
    df["nationality"] = _clean_text(df["nationality"], NATIONALITY_ALIASES)
    df["gender"] = _clean_text(df["gender"], GENDER_ALIASES)
    _numeric(df, ["year", "quarter", "labor_force", "unemployed"])
    return df.reset_index(drop=True)


def transform_sector(raw: pd.DataFrame) -> pd.DataFrame:
    df = _clean_columns(raw)
    _require(df, SECTOR_COLUMNS, "employment_by_sector")
    df = df[SECTOR_COLUMNS].copy()
    df["sector"] = _clean_text(df["sector"])
    df["nationality"] = _clean_text(df["nationality"], NATIONALITY_ALIASES)
    _numeric(df, ["year", "quarter", "employed"])
    return df.reset_index(drop=True)
