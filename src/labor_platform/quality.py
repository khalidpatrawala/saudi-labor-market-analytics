"""Data-quality step: row-level rules (bad rows are quarantined, with the reason) and
dataset-level checks (reported)."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

VALID_NATIONALITY = {"Saudi", "Non-Saudi"}
VALID_GENDER = {"Male", "Female"}


@dataclass
class CheckResult:
    dataset: str
    check_name: str
    status: str          # PASS | WARN | FAIL
    failed_rows: int
    detail: str = ""


def _apply_row_rules(df: pd.DataFrame, rules, dataset: str):
    """rules: list of (name, description, boolean Series that is True when the row FAILS)."""
    checks: list[CheckResult] = []
    bad = pd.Series(False, index=df.index)
    reasons = pd.Series("", index=df.index)
    for name, description, failed in rules:
        failed = failed.fillna(True).astype(bool)
        n = int(failed.sum())
        checks.append(CheckResult(dataset, name, "PASS" if n == 0 else "FAIL", n, description))
        reasons[failed] = reasons[failed] + name + ";"
        bad = bad | failed
    clean = df[~bad].copy()
    quarantine = df[bad].copy()
    quarantine["reasons"] = reasons[bad]
    return clean, quarantine, checks


def _continuity_check(df: pd.DataFrame, dataset: str) -> CheckResult:
    if df.empty:
        return CheckResult(dataset, "period_continuity", "FAIL", 0, "no rows to check")
    ids = sorted({int(y) * 10 + int(q) for y, q in zip(df["year"], df["quarter"])})
    expected, y, q = [], ids[0] // 10, ids[0] % 10
    while y * 10 + q <= ids[-1]:
        expected.append(y * 10 + q)
        q += 1
        if q == 5:
            y, q = y + 1, 1
    missing = sorted(set(expected) - set(ids))
    if missing:
        return CheckResult(dataset, "period_continuity", "WARN", len(missing),
                           "missing quarters: " + ", ".join(str(m) for m in missing[:10]))
    return CheckResult(dataset, "period_continuity", "PASS", 0, f"{len(ids)} consecutive quarters")


def validate_unemployment(df: pd.DataFrame):
    keys = ["year", "quarter", "region", "nationality", "gender"]
    rules = [
        ("no_missing_values", "required fields must not be empty", df[keys + ["labor_force", "unemployed"]].isna().any(axis=1)),
        ("valid_quarter", "quarter must be 1-4", ~df["quarter"].isin([1, 2, 3, 4])),
        ("valid_year", "year must be between 2000 and 2100", ~df["year"].between(2000, 2100)),
        ("non_negative_counts", "labor_force and unemployed must be >= 0", (df["labor_force"] < 0) | (df["unemployed"] < 0)),
        ("unemployed_le_labor_force", "unemployed cannot exceed labor_force", df["unemployed"] > df["labor_force"]),
        ("valid_nationality", "nationality must be Saudi or Non-Saudi", ~df["nationality"].isin(VALID_NATIONALITY)),
        ("valid_gender", "gender must be Male or Female", ~df["gender"].isin(VALID_GENDER)),
        ("no_duplicate_keys", "one row per period/region/nationality/gender", df.duplicated(subset=keys, keep="first")),
    ]
    clean, quarantine, checks = _apply_row_rules(df, rules, "unemployment")
    checks.append(_continuity_check(clean, "unemployment"))
    return _finalise(clean, quarantine, checks, ["year", "quarter", "labor_force", "unemployed"], "unemployment")


def validate_sector(df: pd.DataFrame):
    keys = ["year", "quarter", "sector", "nationality"]
    rules = [
        ("no_missing_values", "required fields must not be empty", df[keys + ["employed"]].isna().any(axis=1)),
        ("valid_quarter", "quarter must be 1-4", ~df["quarter"].isin([1, 2, 3, 4])),
        ("valid_year", "year must be between 2000 and 2100", ~df["year"].between(2000, 2100)),
        ("non_negative_counts", "employed must be >= 0", df["employed"] < 0),
        ("valid_nationality", "nationality must be Saudi or Non-Saudi", ~df["nationality"].isin(VALID_NATIONALITY)),
        ("no_duplicate_keys", "one row per period/sector/nationality", df.duplicated(subset=keys, keep="first")),
    ]
    clean, quarantine, checks = _apply_row_rules(df, rules, "employment_by_sector")
    checks.append(_continuity_check(clean, "employment_by_sector"))
    return _finalise(clean, quarantine, checks, ["year", "quarter", "employed"], "employment_by_sector")


def _finalise(clean, quarantine, checks, int_columns, dataset):
    if clean.empty:
        checks.append(CheckResult(dataset, "minimum_rows", "FAIL", 0, "no valid rows left after validation"))
    else:
        checks.append(CheckResult(dataset, "minimum_rows", "PASS", 0, f"{len(clean)} valid rows"))
    for col in int_columns:
        clean[col] = clean[col].astype("int64")
    return clean.reset_index(drop=True), quarantine.reset_index(drop=True), checks
