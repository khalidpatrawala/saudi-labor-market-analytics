"""Simple, explainable forecast of the unemployment rate (next 4 quarters).

Model: linear regression on a time index plus quarter-of-year dummies. It is evaluated on
a hold-out of the last 4 quarters against two naive baselines (last value, same quarter
last year). The point is a clean workflow with honest evaluation, not a perfect model.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from .analytics import run_query
from .db import Database

MODEL_NAME = "LinearRegression(trend + quarter dummies)"


def _features(period_ids: list[int], t0: int) -> np.ndarray:
    t = np.arange(t0, t0 + len(period_ids)).reshape(-1, 1)
    q = np.array([[1.0 if pid % 10 == k else 0.0 for k in (2, 3, 4)] for pid in period_ids])
    return np.hstack([t, q])


def _next_periods(last_period_id: int, n: int) -> list[int]:
    year, quarter, out = last_period_id // 10, last_period_id % 10, []
    for _ in range(n):
        quarter += 1
        if quarter == 5:
            year, quarter = year + 1, 1
        out.append(year * 10 + quarter)
    return out


def forecast_series(df: pd.DataFrame, horizon: int = 4, test_quarters: int = 4) -> dict:
    """df has columns period_id, unemployment_rate (sorted). Returns predictions and metrics."""
    df = df.dropna(subset=["unemployment_rate"]).sort_values("period_id").reset_index(drop=True)
    n = len(df)
    ids = df["period_id"].astype(int).tolist()
    y = df["unemployment_rate"].astype(float).to_numpy()
    metrics = {"test_quarters": 0, "mae_model": None, "mae_naive": None, "mae_seasonal_naive": None}
    if n >= 12:  # need enough history for a fair hold-out
        split = n - test_quarters
        model = LinearRegression().fit(_features(ids[:split], 0), y[:split])
        pred = model.predict(_features(ids[split:], split))
        actual = y[split:]
        naive = np.repeat(y[split - 1], test_quarters)
        seasonal = y[split - 4: n - 4]
        metrics = {
            "test_quarters": test_quarters,
            "mae_model": float(np.mean(np.abs(actual - pred))),
            "mae_naive": float(np.mean(np.abs(actual - naive))),
            "mae_seasonal_naive": float(np.mean(np.abs(actual - seasonal))),
        }
    model = LinearRegression().fit(_features(ids, 0), y)
    future_ids = _next_periods(ids[-1], horizon)
    preds = np.clip(model.predict(_features(future_ids, n)), 0, None)
    return {"future_ids": future_ids, "predictions": preds.tolist(), "metrics": metrics, "trained_on": n}


def build_forecast(db: Database, run_id: str, horizon: int = 4) -> pd.DataFrame:
    series = {
        "Saudi": run_query(db, "unemployment_trend", digits=6).query("nationality == 'Saudi'"),
        "Non-Saudi": run_query(db, "unemployment_trend", digits=6).query("nationality == 'Non-Saudi'"),
        "All": run_query(db, "national_trend", digits=6),
    }
    rows, metric_rows = [], []
    for nationality, df in series.items():
        if df.empty:
            continue
        result = forecast_series(df, horizon=horizon)
        for pid, value in zip(result["future_ids"], result["predictions"]):
            rows.append((run_id, nationality, pid, f"{pid // 10} Q{pid % 10}", float(value), MODEL_NAME))
        m = result["metrics"]
        metric_rows.append((run_id, nationality, m["test_quarters"], m["mae_model"], m["mae_naive"], m["mae_seasonal_naive"]))
    with db.transaction():
        db.execute("DELETE FROM forecast_unemployment")
        db.execute("DELETE FROM forecast_metrics")
        db.executemany("INSERT INTO forecast_unemployment VALUES (?, ?, ?, ?, ?, ?)", rows)
        db.executemany("INSERT INTO forecast_metrics VALUES (?, ?, ?, ?, ?, ?)", metric_rows)
    return db.query_df("SELECT * FROM forecast_unemployment ORDER BY nationality, period_id")
