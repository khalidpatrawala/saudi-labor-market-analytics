# Turning this project into a resume entry, a portfolio page and interview answers

## 0. Rules that protect you

1. **Make it yours.** Read every file. Change something real: load real data, add a query, add a check, fix a bug. You must be able to explain any line in an interview.
2. **Quote only measured numbers.** Run `python -m labor_platform metrics` and copy from its output.
3. **Be clear about the data.** While the data is synthetic, say "sample data" in the project description and never state findings. After loading real data, you can state findings and name the source.
4. **Do not invent context.** Do not call it a production system, a client project or an employer project. It is a personal portfolio project. Stakeholders in the BRD are personas.

## 1. Resume entry (copy, then fill the brackets from `metrics`)

**Saudi Labor Market Analytics Platform** | Python, SQL, PostgreSQL, pandas, scikit-learn, FastAPI, Streamlit, Docker, GitHub Actions | `github.com/<you>/saudi-labor-market-analytics` | `<live link>`

- Built an ETL pipeline loading quarterly labour-market data into a star schema (PostgreSQL / SQLite) with **[18] automated data-quality checks** and quarantine of invalid rows.
- Wrote **[13] SQL analyses** (window functions: `LAG`, `RANK`, rolling averages) answering **[8] business requirements** documented in a BRD with user stories and a UAT test plan.
- Delivered a Streamlit dashboard and FastAPI service backed by **[19] automated tests** and CI (GitHub Actions, SQLite and PostgreSQL jobs).
- Forecast next-4-quarter unemployment and evaluated it on a hold-out against naive baselines (**MAE [x.xx] vs [y.yy] percentage points**).
- *(After real data)* Analysed **[N] quarters** of official data (**[source]**) and found **[finding 1]**, **[finding 2]**.

Short version (if space is tight): *"Built an end-to-end labour-market analytics platform (ETL, 18 data-quality checks, star schema, 13 SQL analyses, forecast, API, dashboard, CI)."* Replace numbers with yours.

## 2. ATS keywords this project lets you use truthfully

Data analysis, SQL, window functions, PostgreSQL, SQLite, ETL pipeline, data quality, data validation, data modelling, star schema, dimensional modelling, KPI reporting, dashboard, Streamlit, Python, pandas, NumPy, scikit-learn, forecasting, time series, REST API, FastAPI, Docker, Docker Compose, Git, GitHub Actions, CI, unit testing, integration testing, business requirements document (BRD), user stories, acceptance criteria, UAT, test plan, traceability matrix, data dictionary, documentation.

Only keep the keywords you can discuss. If you did not run the PostgreSQL path, test it first (Part D of the run guide) or leave PostgreSQL out of the skills line.

## 3. Portfolio page outline

1. **Title and one-line pitch** (what question it answers, for whom).
2. **Links**: live dashboard, GitHub, API docs.
3. **Screenshots**: dashboard tabs, the data-quality tab, the API docs.
4. **Architecture diagram**: the one in the README.
5. **Key findings** (real data only): 3 bullets with numbers and the source.
6. **Data quality**: what you found wrong in the raw data and how the pipeline handles it.
7. **SQL showcase**: paste your two best queries with a one-line explanation each.
8. **Model honesty**: hold-out MAE table and what the model cannot do.
9. **Decisions and trade-offs**: copy from the README, add your own.
10. **What I would do next.**

## 4. LinkedIn post template

> I built an end-to-end labour-market analytics project: ETL → data-quality checks → star schema → SQL analysis → forecast → API and dashboard, with tests and CI. The part I learned most from: [one real thing, e.g. how many raw rows failed validation and why]. Code and live demo: [links]. Feedback welcome.

## 5. Interview questions and answer outlines

1. **Walk me through the project.** Problem, data, pipeline stages, what you analysed, what you would improve. Two minutes.
2. **Why a star schema?** Simple joins, fast aggregations, clear grain; facts hold counts, dimensions hold labels.
3. **How do you calculate the unemployment rate and why not average regional rates?** Sum counts first, then divide; averaging rates weights small regions equally and gives the wrong national rate.
4. **What do the window functions do?** `LAG(...,4)` for year-over-year change, `RANK()` for regions, a 3-preceding rolling `AVG` for smoothing. Explain `PARTITION BY` and `ORDER BY`.
5. **How do you handle bad data?** Rule-based validation, quarantine with reasons, run history, hard failure when nothing valid is left. Give your own real example.
6. **What does idempotent mean here and how did you achieve it?** Same input gives the same tables; delete and insert inside one transaction.
7. **How did you evaluate the forecast?** Hold-out of the last 4 quarters versus naive and seasonal-naive baselines. If the model does not beat them, say so.
8. **What would break at 100x the data?** Row-by-row inserts and pandas in memory; move to bulk loads (COPY), partitioning, incremental loads, an orchestrator.
9. **SQLite vs PostgreSQL: what differed?** Placeholder style, no `ROUND(double)` in PostgreSQL, type names. Show the small DB layer and the CI job.
10. **How would you schedule and monitor it?** Cron or GitHub Actions or Airflow; alert on failed runs and failed checks (the tables already record both).
11. **How did you gather requirements?** Business problem, personas, BR/FR/NFR, user stories with acceptance criteria, traceability to queries and tests. Be honest that the personas were your own.
12. **What is the biggest limitation?** Aggregated data only; definitions may change between publications; the model is deliberately simple.

## 6. Checklist: make it yours before you apply

- [ ] Ran everything from a fresh clone and fixed what broke.
- [ ] Loaded real data and updated `source.json`.
- [ ] Wrote 3 real findings in the README with the source and date.
- [ ] Added at least one new SQL query and one new data-quality check, with tests.
- [ ] Ran the PostgreSQL path and noted any fixes.
- [ ] Filled in the UAT table in `docs/TEST_PLAN.md`.
- [ ] Deployed the dashboard (free host) and added the link to the README, resume and LinkedIn.
- [ ] Pinned the repo on GitHub and added a short description and topics.
