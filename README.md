# Saudi Labor Market Analytics Platform

An end-to-end data project: **extract → transform → validate → load (star schema) → SQL analytics → forecast → REST API + dashboard**, with tests, Docker and CI.

> **Read this first: the bundled data is SYNTHETIC.** It is randomly generated so the project runs offline. It is *not* official statistics and says nothing real about Saudi Arabia. The dashboard shows a warning banner while synthetic data is loaded. Replace it with real published data (guide: [`docs/RUN_GUIDE.md`](docs/RUN_GUIDE.md), "Use real data") before you state any finding.

## What it does

| Layer | What it contains |
|---|---|
| Ingest | Reads two quarterly CSVs (labour force by region/nationality/gender, employment by sector) |
| Clean | Standardises names, labels and number formats (`transform.py`) |
| Validate | 18 data-quality checks; bad rows go to a **quarantine** file with the reason, never silently dropped (`quality.py`) |
| Store | Star schema (5 dimensions, 2 facts, run history, DQ report) in SQLite or PostgreSQL (`sql/schema.sql`) |
| Analyse | 13 portable SQL queries: KPIs, window functions (`LAG`, `RANK`, rolling average), shares, growth (`sql/analysis_queries.sql`) |
| Forecast | Linear trend + quarter dummies, evaluated on a hold-out against two naive baselines (`forecast.py`) |
| Serve | FastAPI (`/docs`) and a Streamlit dashboard with a data-quality tab |
| Quality | 19 automated tests, GitHub Actions CI (SQLite and PostgreSQL jobs), Docker Compose |

```mermaid
flowchart LR
    A[CSV files<br/>data/raw] --> B[Transform<br/>clean + standardise]
    B --> C{Validate<br/>18 checks}
    C -- bad rows --> Q[Quarantine CSV<br/>with reasons]
    C -- good rows --> D[(Star schema<br/>SQLite / PostgreSQL)]
    D --> E[13 SQL analyses]
    D --> F[Forecast + hold-out MAE]
    E --> G[FastAPI]
    E --> H[Streamlit dashboard]
    F --> G
    F --> H
    C --> R[(data_quality_report)]
    R --> H
```

## Quick start (about 5 minutes)

Requires Python 3.10+. Full beginner guide with Windows/macOS/Linux commands: [`docs/RUN_GUIDE.md`](docs/RUN_GUIDE.md).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pip install -e .

python -m labor_platform run --sample-if-missing   # build the database
python -m labor_platform metrics                    # measured numbers about your run
python -m pytest -q                                 # run the tests
uvicorn labor_platform.api:app --reload             # API docs at http://127.0.0.1:8000/docs
streamlit run dashboard/app.py                      # dashboard at http://localhost:8501
```

With Docker and PostgreSQL: `docker compose up -d db && docker compose run --rm pipeline && docker compose up -d api dashboard`.

## Project structure

```
saudi-labor-market-analytics/
├── data/raw/                 input CSVs + source.json (synthetic sample included)
├── sql/
│   ├── schema.sql            star schema (portable SQL)
│   └── analysis_queries.sql  13 named analytical queries
├── src/labor_platform/       config, db, extract, transform, quality, load,
│                             pipeline, analytics, forecast, metrics, api, CLI
├── dashboard/app.py          Streamlit dashboard
├── tests/                    19 tests (the API test runs when FastAPI is installed)
├── docs/                     business requirements, test plan, data dictionary, run guide, resume guide
├── Dockerfile, docker-compose.yml, Makefile, .github/workflows/ci.yml
└── requirements.txt, pyproject.toml
```

## Business questions answered

Eight business requirements (BR-1 to BR-8) are traced to SQL queries, dashboard tabs and tests in [`docs/BUSINESS_REQUIREMENTS.md`](docs/BUSINESS_REQUIREMENTS.md). Examples: *How has Saudi unemployment changed year over year? Which regions are above the national rate? In which sectors is the Saudi share of employment lowest?*

## Design decisions (good interview material)

- **SQL-first, no ORM.** The schema and queries are plain SQL, readable and portable between SQLite and PostgreSQL.
- **SQLite by default, PostgreSQL by configuration.** Zero-setup for learning; production-style database via `DATABASE_URL`.
- **Quarantine instead of delete.** Invalid rows are saved with the failed rule, so data problems are visible and fixable.
- **Idempotent full refresh.** Re-running the pipeline gives the same tables, inside one transaction (all-or-nothing).
- **Honest forecasting.** The model must beat naive baselines on a hold-out, and the dashboard shows that comparison.
- **Measured claims only.** `python -m labor_platform metrics` prints the numbers you may quote.

## Limitations and next steps

- Replace the synthetic sample with real data and write up your findings.
- The PostgreSQL path is covered by the CI job and compose file; run it once yourself and note any fix you needed.
- Ideas: scheduled refresh (cron/GitHub Actions or Airflow), dbt models, regional forecasts, a Power BI / Tableau version of the dashboard, data-freshness alerts.

## Licence

MIT, see [LICENSE](LICENSE).
