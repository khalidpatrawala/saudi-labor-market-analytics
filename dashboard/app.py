"""Streamlit dashboard.   Run:  streamlit run dashboard/app.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from labor_platform import config  # noqa: E402
from labor_platform.analytics import kpis, run_query  # noqa: E402
from labor_platform.db import Database  # noqa: E402

st.set_page_config(page_title="Saudi Labor Market Analytics", page_icon="📊", layout="wide")


@st.cache_data(ttl=300)
def fetch(name: str) -> pd.DataFrame:
    with Database(config.database_url()) as db:
        return run_query(db, name)


@st.cache_data(ttl=300)
def fetch_sql(sql: str) -> pd.DataFrame:
    with Database(config.database_url()) as db:
        return db.query_df(sql)


st.title("📊 Saudi Labor Market Analytics")

def ensure_database() -> None:
    """First start (e.g. on a free cloud host): build the database if it does not exist yet."""
    with Database(config.database_url()) as db:
        ready = db.table_exists("fact_labor_force") and int(db.scalar("SELECT COUNT(*) FROM fact_labor_force") or 0) > 0
    if not ready:
        from labor_platform.pipeline import run

        with st.spinner("First start: running the data pipeline..."):
            run(sample_if_missing=True)


try:
    ensure_database()
    meta = fetch_sql("SELECT meta_key, meta_value FROM meta")
    meta = dict(zip(meta["meta_key"], meta["meta_value"]))
    with Database(config.database_url()) as db:
        k = kpis(db)
except Exception:
    st.error("The database is empty. Run the pipeline first:  `python -m labor_platform run --sample-if-missing`")
    st.stop()

if meta.get("is_synthetic") == "1":
    st.warning("⚠️ SYNTHETIC SAMPLE DATA - randomly generated, not official statistics. "
               "Load real data (see docs/RUN_GUIDE.md) before drawing conclusions.")
st.caption(f"Data source: {meta.get('source', 'unknown')}  |  Latest quarter: {k.get('period_label')}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Overall unemployment", f"{k['national_unemployment_rate']:.1f}%")
c2.metric("Saudi unemployment", f"{k['saudi_unemployment_rate']:.1f}%")
c3.metric("Non-Saudi unemployment", f"{k['non_saudi_unemployment_rate']:.1f}%")
c4.metric("Saudi female unemployment", f"{k['saudi_female_unemployment_rate']:.1f}%")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Trends", "Regions", "Sectors", "Forecast", "Data quality"])

with tab1:
    trend = fetch("unemployment_trend")
    nats = st.multiselect("Nationality", sorted(trend["nationality"].unique()), default=sorted(trend["nationality"].unique()))
    view = trend[trend["nationality"].isin(nats)].pivot(index="period_label", columns="nationality", values="unemployment_rate")
    st.subheader("Unemployment rate by quarter (%)")
    st.line_chart(view)
    st.subheader("Year-over-year change (percentage points)")
    yoy = fetch("yoy_change").dropna(subset=["yoy_change_pp"])
    st.line_chart(yoy[yoy["nationality"].isin(nats)].pivot(index="period_label", columns="nationality", values="yoy_change_pp"))

with tab2:
    st.subheader("Saudi unemployment by region (latest quarter)")
    rank = fetch("region_ranking_latest")
    st.bar_chart(rank.set_index("region_name")["saudi_unemployment_rate"])
    st.subheader("Regions above the Saudi national rate")
    st.dataframe(fetch("regions_above_national"), use_container_width=True, hide_index=True)

with tab3:
    left, right = st.columns(2)
    with left:
        st.subheader("Employment share by sector")
        st.bar_chart(fetch("sector_share_latest").set_index("sector_name")["share_pct"])
    with right:
        st.subheader("Saudi share within each sector (%)")
        st.bar_chart(fetch("sector_saudization_latest").set_index("sector_name")["saudi_share_pct"])
    st.subheader("Employment growth vs 4 years earlier (%)")
    st.dataframe(fetch("sector_growth_4yr"), use_container_width=True, hide_index=True)

with tab4:
    fc = fetch_sql("SELECT nationality, period_label, predicted_rate FROM forecast_unemployment ORDER BY nationality, period_id")
    st.subheader("Forecast: next 4 quarters (%)")
    if fc.empty:
        st.info("No forecast available. Re-run the pipeline without --no-forecast.")
    else:
        st.line_chart(fc.pivot(index="period_label", columns="nationality", values="predicted_rate"))
        st.dataframe(fc.round(2), use_container_width=True, hide_index=True)
    fm = fetch_sql("SELECT nationality, test_quarters, mae_model, mae_naive, mae_seasonal_naive FROM forecast_metrics")
    st.subheader("Hold-out evaluation (MAE in percentage points - lower is better)")
    st.dataframe(fm.round(3), use_container_width=True, hide_index=True)
    st.caption("A simple model is only useful if it beats naive baselines. Compare the columns honestly.")

with tab5:
    st.subheader("Latest data-quality report")
    dq = fetch_sql("SELECT dataset, check_name, status, failed_rows, detail FROM data_quality_report "
                   "WHERE run_id = (SELECT meta_value FROM meta WHERE meta_key = 'last_run_id')")
    st.dataframe(dq, use_container_width=True, hide_index=True)
    st.subheader("Pipeline runs")
    st.dataframe(fetch_sql("SELECT * FROM pipeline_runs ORDER BY started_at DESC"), use_container_width=True, hide_index=True)
