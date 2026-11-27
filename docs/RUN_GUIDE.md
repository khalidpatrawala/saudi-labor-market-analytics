# Run guide (step by step)

Follow the parts in order. Every command is copy-paste. Time needed: about 15 minutes for Part A to C.

## Part A: Install the tools

1. **Python 3.10 or newer.** Check with `python --version` (on macOS/Linux you may need `python3`). Install from python.org if needed. On Windows, tick "Add Python to PATH".
2. **A code editor**, for example VS Code.
3. *Optional:* Git, Docker Desktop (only for Part D), and "DB Browser for SQLite" (to look inside the database).

## Part B: Run it on your computer (SQLite, no database setup)

Open a terminal **inside the project folder** (the folder that contains `README.md`).

**1. Create and activate a virtual environment**

| System | Commands |
|---|---|
| Windows PowerShell | `python -m venv .venv` then `.venv\Scripts\Activate.ps1` |
| Windows cmd | `python -m venv .venv` then `.venv\Scripts\activate.bat` |
| macOS / Linux | `python3 -m venv .venv` then `source .venv/bin/activate` |

If PowerShell blocks the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again. You know it worked when the prompt starts with `(.venv)`.

**2. Install the dependencies**

```
pip install -r requirements-dev.txt
pip install -e .
```

**3. Build the database from the sample data**

```
python -m labor_platform run --sample-if-missing
```

Expected: five numbered steps, then a summary like `rows_labor_force: 1456 ... checks_passed: 18`. A file `data/labor.db` appears.

**4. See the measured numbers**

```
python -m labor_platform metrics
```

**5. Run the tests**

```
python -m pytest -q
```

Expected: all tests pass (the API test only runs when FastAPI is installed, which `requirements-dev.txt` does).

**6. Start the API** (leave it running)

```
uvicorn labor_platform.api:app --reload
```

Open http://127.0.0.1:8000/docs, click an endpoint, then "Try it out". Stop with `Ctrl+C`.

**7. Start the dashboard** (new terminal, activate the environment again)

```
streamlit run dashboard/app.py
```

Open http://localhost:8501. You will see a yellow "SYNTHETIC SAMPLE DATA" banner. That is intentional.

**8. See the data-quality step catch bad data**

```
python -m labor_platform sample --with-errors
python -m labor_platform run
```

Look in `data/quarantine/`: the 5 bad rows are saved with the rule they broke. Open the dashboard's "Data quality" tab. Then restore clean data with `python -m labor_platform sample` and run the pipeline again.

## Part C: Explore the SQL

Open `data/labor.db` in DB Browser for SQLite (or run `sqlite3 data/labor.db`). Open `sql/analysis_queries.sql`, copy one query and run it. Change it. Add your own. This is the skill recruiters test, so spend time here.

## Part D: PostgreSQL with Docker (optional, stronger for your CV)

```
docker compose up -d db
docker compose run --rm pipeline
docker compose up -d api dashboard
```

API at http://localhost:8000/docs, dashboard at http://localhost:8501. Stop everything with `docker compose down`.

Without Docker: install PostgreSQL, create a database, then set `DATABASE_URL`, for example
`postgresql://labor:labor@localhost:5432/labor`, and run Part B step 3 again.

The PostgreSQL path is exercised by the CI job in `.github/workflows/ci.yml`. If you hit a PostgreSQL-specific problem, fixing it and writing the fix in your README is excellent portfolio material.

## Part E: Use REAL data (required before you claim any findings)

1. Find an official source. Check the General Authority for Statistics (GASTAT) labour-market publications and the national open data portal for what is currently available. Check each dataset's terms of use. Do not scrape websites that forbid it.
2. Reshape it into the two CSV files below (Excel or Power Query is fine). Put them in `data/raw/`, replacing the sample files.

   | `unemployment.csv` | `employment_by_sector.csv` |
   |---|---|
   | `year, quarter, region, nationality, gender, labor_force, unemployed` | `year, quarter, sector, nationality, employed` |

   - `nationality` = `Saudi` or `Non-Saudi`; `gender` = `Male` or `Female`; `quarter` = 1 to 4.
   - If the source has only some of these breakdowns, adapt `sql/schema.sql`, `transform.py` and `quality.py` yourself. This is the best way to learn the project.
3. Edit `data/raw/source.json` to describe the source and set `"is_synthetic": false`, for example:
   ```json
   {"source": "GASTAT Labour Force Survey, Q1 2019 to Q2 2025, downloaded on 2026-12-01", "is_synthetic": false}
   ```
4. Run `python -m labor_platform run`. Read the quarantine files and the data-quality report: they tell you what is wrong with the raw data.
5. Write down three real findings (see `docs/RESUME_AND_PORTFOLIO.md`).

## Part F: Publish it

1. Create a GitHub repository and push the project (`git init`, `git add .`, `git commit`, `git push`). The CI badge job runs the tests for you.
2. Free dashboard hosting: Streamlit Community Cloud can deploy `dashboard/app.py` from your GitHub repo. The dashboard builds the database on first start. Check the host's current limits and requirements before you rely on it.
3. Put the repo link and the live link at the top of your resume and portfolio.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found | Try `python3`; reinstall Python with "Add to PATH" |
| `No module named labor_platform` | Run `pip install -e .` inside the project folder, or set `PYTHONPATH=src` |
| `Missing input file ... unemployment.csv` | Run `python -m labor_platform sample`, or add your CSVs to `data/raw/` |
| `missing required column(s)` | Your CSV headers differ; rename them to the names in Part E |
| `Validation left no valid rows` | Open `data/quarantine/*.csv` and read the `reasons` column |
| Dashboard says "database is empty" | Run the pipeline (Part B step 3) |
| API returns 503 | Same: the pipeline has not been run |
| `pip install` fails on `psycopg2-binary` | Use Python 3.10-3.12, or remove that line if you only use SQLite |
| Port already in use | Add `--port 8001` (API) or `--server.port 8502` (Streamlit) |
