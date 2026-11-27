# Test plan and UAT

## 1. Strategy

| Level | What | How |
|---|---|---|
| Unit | transform and validation rules, forecast maths | `tests/test_transform_quality.py`, `tests/test_forecast_api.py` |
| Integration | full pipeline into a temporary database; SQL results checked against hand-calculated answers | `tests/test_pipeline_sql.py` |
| API | endpoints return the expected shape and errors | `tests/test_forecast_api.py` (runs when FastAPI + httpx are installed) |
| CI | tests on every push; pipeline smoke test on SQLite and PostgreSQL | `.github/workflows/ci.yml` |
| UAT | a person follows the script below and records the result | section 3 |

Run all automated tests: `python -m pytest -q`.

## 2. Automated tests

| Test | What it proves |
|---|---|
| labels_and_numbers_are_standardised | "non saudi", "F", "1,000" become Non-Saudi, Female, 1000 |
| missing_column_raises_clear_error | wrong headers give a readable error |
| each_rule_quarantines_its_row | six kinds of bad rows are isolated; good row loads |
| clean_data_passes_everything | no false alarms on clean data |
| missing_quarter_is_reported_as_warning | gaps in the time series are reported |
| sector_validation | sector rules work |
| kpis_match_hand_calculation | KPI rates equal manual arithmetic (13.33%, 0.8%, 5.5%, 20%, 10%) |
| sector_queries | share and Saudi share equal manual arithmetic |
| yoy_uses_lag_of_four_quarters | YoY = 14% - 10% = 4.0 pp; first four quarters are empty |
| every_named_query_runs | all 13 queries execute |
| rerun_is_idempotent | two runs give identical table sizes and two run records |
| pipeline_aborts_when_nothing_valid | no valid rows: run fails, recorded as FAILED |
| postgres_placeholder_translation | `?` and `:name` convert correctly for PostgreSQL |
| recovers_a_clean_linear_trend | forecast follows a known trend within 0.05 pp |
| short_series_skips_metrics | short history still forecasts, without fake metrics |
| full_pipeline_on_sample_data | 18/18 checks pass; 12 forecast rows; metrics stored |
| dirty_sample_is_quarantined_not_loaded | 5 bad rows quarantined, 1456 good rows loaded |
| api endpoints | health, meta, kpis, trend filter, 404, ranking, forecast, queries |

## 3. User acceptance test (UAT) script

Run on a fresh clone. Record Pass/Fail and notes. Anything that fails goes into the defect log (section 4).

| ID | Requirement | Steps | Expected result | Pass/Fail | Notes |
|---|---|---|---|---|---|
| UAT-01 | NFR-4 | Follow README quick start | Pipeline completes; summary shows 18 of 18 checks passed | | |
| UAT-02 | FR-8 | Open the dashboard | Yellow synthetic-data banner is visible | | |
| UAT-03 | BR-1 | Look at the KPI cards | Four rates shown for the same quarter label | | |
| UAT-04 | BR-2 | Trends tab: untick "Non-Saudi" | Chart shows only Saudi | | |
| UAT-05 | BR-3 | Trends tab: YoY chart | No values for the first four quarters | | |
| UAT-06 | BR-4 | Regions tab | Bars sorted high to low; table lists only regions above the Saudi national rate | | |
| UAT-07 | BR-6/7 | Sectors tab | Share, Saudi share and growth shown for all 12 sectors | | |
| UAT-08 | FR-6 | Forecast tab | 4 future quarters per series; MAE table shown | | |
| UAT-09 | FR-2 | Run `sample --with-errors`, then `run` | 5 rows in `data/quarantine/`; failed checks visible in the Data quality tab | | |
| UAT-10 | NFR-2 | Run the pipeline twice | Row counts unchanged; two successful runs listed | | |
| UAT-11 | FR-7 | Open `/docs`, call `/kpis` and `/unemployment/trend?nationality=Saudi` | JSON returned; unknown nationality returns 404 | | |
| UAT-12 | FR-1 | Rename a CSV column and run | Clear "missing required column" error | | |

## 4. Defect log template

| ID | Date | Found in | Description | Severity (H/M/L) | Status | Fix / commit |
|---|---|---|---|---|---|---|
| | | | | | | |

## 5. Exit criteria

All automated tests pass; UAT-01 to UAT-12 pass or have an accepted, documented defect; README quick start works on a fresh machine.
