# Business Requirements Document (BRD)

**Project:** Saudi Labor Market Analytics Platform  |  **Version:** 1.0 (draft)  |  **Author:** Khalid Patrawala

> This is a learning-project BRD. The stakeholders below are **fictional personas**, not real clients. Do not present them as real employers or customers. Edit this document as you decide your own scope; the point is to practise real business-analysis writing.

## 1. Background and problem

Labour-market figures are published as separate tables and reports. An analyst who wants to answer "what is changing, where, and for whom?" must repeatedly download, clean and recombine them, and cannot easily tell whether the data is trustworthy.

## 2. Objectives

1. Provide one trusted, validated dataset of quarterly labour-market indicators.
2. Answer eight recurring business questions (section 5) with reproducible SQL.
3. Make data quality visible, not hidden.
4. Let non-technical users explore the results (dashboard) and let other systems consume them (API).

## 3. Stakeholders (personas)

| Persona | Interest | Primary need |
|---|---|---|
| Workforce policy analyst | Trends and regional gaps | Reliable KPIs and rankings |
| Programme manager (employment initiatives) | Sector and nationality mix | Sector share and Saudi share by sector |
| Data engineer / maintainer | Pipeline health | Run history, data-quality report, tests |
| Report consumer (executive) | Quick understanding | One-page dashboard with clear caveats |

## 4. Scope

**In scope:** quarterly unemployment (region x nationality x gender) and employment by sector (sector x nationality); validation; star schema; SQL analyses; 4-quarter forecast; API; dashboard.
**Out of scope:** individual-level data, wages, job-posting data, real-time feeds, user authentication.

## 5. Business requirements

| ID | Business requirement | Delivered by (query / feature) |
|---|---|---|
| BR-1 | See headline KPIs for the latest quarter | `kpi_summary`; dashboard KPI cards |
| BR-2 | See unemployment over time by nationality | `unemployment_trend`, `national_trend` |
| BR-3 | Understand direction of change (YoY, smoothed) | `yoy_change`, `rolling_4q_avg` |
| BR-4 | Identify regions with high / above-average Saudi unemployment | `region_ranking_latest`, `regions_above_national` |
| BR-5 | Compare Saudi unemployment by gender | `gender_gap_latest` |
| BR-6 | See sector employment size and growth | `sector_share_latest`, `sector_growth_4yr` |
| BR-7 | Track the Saudi share of employment, overall and by sector | `saudization_trend`, `sector_saudization_latest` |
| BR-8 | See each region's share of the labour force | `region_labor_force_share_latest` |

## 6. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | The system shall load two input CSV files and standardise column names, labels and number formats. |
| FR-2 | The system shall validate every row and quarantine invalid rows with the rule(s) broken. |
| FR-3 | The system shall record every run (status, rows loaded, rows quarantined) and every check result. |
| FR-4 | The system shall store data in a star schema and refresh it atomically (all-or-nothing). |
| FR-5 | The system shall provide the queries listed in section 5. |
| FR-6 | The system shall forecast the next 4 quarters and report accuracy against naive baselines. |
| FR-7 | The system shall expose results through a REST API and a dashboard. |
| FR-8 | The dashboard and API shall disclose when the data is synthetic. |

## 7. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Runs on a laptop with Python 3.10+ and no database setup (SQLite); supports PostgreSQL by configuration. |
| NFR-2 | Re-running the pipeline is idempotent (same input gives same tables). |
| NFR-3 | Core logic is covered by automated tests that run in CI. |
| NFR-4 | A new user can run the project from the README in under 15 minutes. |
| NFR-5 | Documentation covers data definitions, metric definitions and run steps. |

## 8. User stories and acceptance criteria

**US-1 (BR-1, BR-2).** As a workforce policy analyst, I want the latest unemployment rate by nationality and its trend, so that I can brief my manager quickly.
*Acceptance:* Given the pipeline has run, when I open the dashboard, then I see the latest quarter's overall, Saudi, Non-Saudi and Saudi female rates, and a line chart by quarter for each nationality.

**US-2 (BR-4).** As a programme manager, I want regions ranked by Saudi unemployment, so that I can target support.
*Acceptance:* Given data for the latest quarter, when I open the Regions tab, then regions are shown from highest to lowest and the regions above the Saudi national rate are listed with the gap in percentage points.

**US-3 (BR-6, BR-7).** As a programme manager, I want each sector's size, growth and Saudi share, so that I can see where Saudi participation is low.
*Acceptance:* when I open the Sectors tab, then I see the employment share, the Saudi share, and growth versus four years earlier for every sector.

**US-4 (FR-2, FR-3).** As a data maintainer, I want invalid rows isolated with reasons, so that bad data never silently changes results.
*Acceptance:* Given a file with a negative count, an impossible quarter and a duplicate, when I run the pipeline, then those rows are written to `data/quarantine/` with the reasons, the other rows load, and the data-quality tab shows the failed checks.

**US-5 (FR-8).** As a report consumer, I want to know if I am looking at sample data, so that I do not quote it as fact.
*Acceptance:* Given `source.json` has `is_synthetic: true`, when I open the dashboard or call `/meta`, then I see a clear synthetic-data warning or flag.

## 9. Assumptions, constraints and risks

| Type | Item | Mitigation |
|---|---|---|
| Assumption | Real data can be reshaped into the two CSV layouts | Section 5 of `RUN_GUIDE.md` explains the mapping; adapt the schema if needed |
| Constraint | Published data is quarterly and aggregated | No individual-level analysis |
| Risk | Definitions differ between publications (e.g. revised series) | Record the source and date in `source.json`; document differences |
| Risk | Forecast looks more certain than it is | Show hold-out error and baselines next to the forecast |
| Risk | Synthetic data mistaken for real | Banner, API flag, README warning |

## 10. Traceability

| Requirement | Query / component | Dashboard location | Test |
|---|---|---|---|
| BR-1 | kpi_summary | KPI cards | `test_kpis_match_hand_calculation` |
| BR-2, BR-3 | unemployment_trend, yoy_change, rolling_4q_avg | Trends tab | `test_yoy_uses_lag_of_four_quarters` |
| BR-4, BR-5 | region_ranking_latest, regions_above_national, gender_gap_latest | Regions tab | `test_every_named_query_runs` |
| BR-6, BR-7 | sector_* , saudization_trend | Sectors tab | `test_sector_queries` |
| FR-2, FR-3 | quality.py, pipeline.py | Data quality tab | `test_each_rule_quarantines_its_row` |
| FR-6 | forecast.py | Forecast tab | `test_recovers_a_clean_linear_trend` |
| NFR-2 | load.py | n/a | `test_rerun_is_idempotent` |
