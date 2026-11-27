# Data dictionary

## Input files (`data/raw/`)

**unemployment.csv** (one row per period, region, nationality, gender)

| Column | Type | Rule |
|---|---|---|
| year | integer | 2000-2100 |
| quarter | integer | 1-4 |
| region | text | administrative region name |
| nationality | text | `Saudi` or `Non-Saudi` (common spellings are standardised) |
| gender | text | `Male` or `Female` (`M`/`F` accepted) |
| labor_force | integer | >= 0 (people employed + unemployed) |
| unemployed | integer | >= 0 and <= labor_force |

**employment_by_sector.csv** (one row per period, sector, nationality): `year, quarter, sector, nationality, employed` with the same rules; `employed >= 0`.

**source.json**: `{"source": "...", "is_synthetic": true|false}`. Shown on the dashboard; the banner appears when `is_synthetic` is true.

## Database tables

| Table | Grain / purpose | Key columns |
|---|---|---|
| dim_period | one row per quarter | period_id = year*10 + quarter (e.g. 20243), year, quarter, period_label, period_start |
| dim_region | one row per region | region_id, region_name |
| dim_sector | one row per sector | sector_id, sector_name |
| dim_nationality | Saudi, Non-Saudi | nationality_id, nationality |
| dim_gender | Male, Female | gender_id, gender |
| fact_labor_force | period x region x nationality x gender | labor_force, unemployed |
| fact_employment_sector | period x sector x nationality | employed |
| pipeline_runs | one row per pipeline run | run_id, status, rows loaded/quarantined, is_synthetic |
| data_quality_report | one row per check per run | dataset, check_name, status (PASS/WARN/FAIL), failed_rows, detail |
| forecast_unemployment | next 4 quarters per series | nationality (Saudi, Non-Saudi, All), period_label, predicted_rate |
| forecast_metrics | hold-out evaluation per series | mae_model, mae_naive, mae_seasonal_naive |
| meta | key/value info | source, is_synthetic, last_run_id |

## Metric definitions

| Metric | Definition |
|---|---|
| Unemployment rate | 100 x SUM(unemployed) / SUM(labor_force) for the chosen group and period. Always sum the counts first; never average the regional rates |
| YoY change (pp) | rate this quarter minus the rate 4 quarters earlier, in percentage points |
| Rolling 4-quarter average | average of the current and previous 3 quarterly rates |
| Saudi share of employment | 100 x Saudi employed / total employed |
| Sector growth | 100 x (employed latest - employed 4 years earlier) / employed 4 years earlier |
| MAE | mean absolute error of the hold-out forecast, in percentage points |

## Data-quality checks

Row-level (failing rows are quarantined): no_missing_values, valid_quarter, valid_year, non_negative_counts, unemployed_le_labor_force, valid_nationality, valid_gender, no_duplicate_keys. Dataset-level (reported): period_continuity (WARN when quarters are missing), minimum_rows.
