-- Analytical queries for the Saudi Labor Market Analytics Platform.
-- Portable SQL (SQLite and PostgreSQL). Each query starts with "-- name: <id>".
-- Business questions are listed in docs/BUSINESS_REQUIREMENTS.md (BR-1 ... BR-8).

-- name: kpi_summary
-- BR-1: headline KPIs for the latest quarter.
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_labor_force),
agg AS (
    SELECT n.nationality, g.gender, SUM(f.labor_force) AS lf, SUM(f.unemployed) AS un
    FROM fact_labor_force f
    JOIN dim_nationality n ON n.nationality_id = f.nationality_id
    JOIN dim_gender g ON g.gender_id = f.gender_id
    JOIN latest l ON f.period_id = l.pid
    GROUP BY n.nationality, g.gender
)
SELECT
    (SELECT p.period_label FROM dim_period p JOIN latest l ON p.period_id = l.pid) AS period_label,
    100.0 * SUM(un) / NULLIF(SUM(lf), 0) AS national_unemployment_rate,
    100.0 * SUM(CASE WHEN nationality = 'Saudi' THEN un ELSE 0 END)
          / NULLIF(SUM(CASE WHEN nationality = 'Saudi' THEN lf ELSE 0 END), 0) AS saudi_unemployment_rate,
    100.0 * SUM(CASE WHEN nationality = 'Non-Saudi' THEN un ELSE 0 END)
          / NULLIF(SUM(CASE WHEN nationality = 'Non-Saudi' THEN lf ELSE 0 END), 0) AS non_saudi_unemployment_rate,
    100.0 * SUM(CASE WHEN nationality = 'Saudi' AND gender = 'Female' THEN un ELSE 0 END)
          / NULLIF(SUM(CASE WHEN nationality = 'Saudi' AND gender = 'Female' THEN lf ELSE 0 END), 0) AS saudi_female_unemployment_rate,
    100.0 * SUM(CASE WHEN nationality = 'Saudi' AND gender = 'Male' THEN un ELSE 0 END)
          / NULLIF(SUM(CASE WHEN nationality = 'Saudi' AND gender = 'Male' THEN lf ELSE 0 END), 0) AS saudi_male_unemployment_rate,
    SUM(lf) AS total_labor_force
FROM agg;

-- name: unemployment_trend
-- BR-2: unemployment rate by quarter and nationality.
SELECT p.period_id, p.period_label, n.nationality,
       100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS unemployment_rate
FROM fact_labor_force f
JOIN dim_period p ON p.period_id = f.period_id
JOIN dim_nationality n ON n.nationality_id = f.nationality_id
GROUP BY p.period_id, p.period_label, n.nationality
ORDER BY p.period_id, n.nationality;

-- name: national_trend
-- BR-2: overall unemployment rate by quarter (all nationalities).
SELECT p.period_id, p.period_label,
       100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS unemployment_rate
FROM fact_labor_force f
JOIN dim_period p ON p.period_id = f.period_id
GROUP BY p.period_id, p.period_label
ORDER BY p.period_id;

-- name: yoy_change
-- BR-3: year-over-year change in percentage points (LAG over 4 quarters).
WITH t AS (
    SELECT p.period_id, p.period_label, n.nationality,
           100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS unemployment_rate
    FROM fact_labor_force f
    JOIN dim_period p ON p.period_id = f.period_id
    JOIN dim_nationality n ON n.nationality_id = f.nationality_id
    GROUP BY p.period_id, p.period_label, n.nationality
)
SELECT period_id, period_label, nationality, unemployment_rate,
       unemployment_rate - LAG(unemployment_rate, 4) OVER (PARTITION BY nationality ORDER BY period_id) AS yoy_change_pp
FROM t
ORDER BY period_id, nationality;

-- name: rolling_4q_avg
-- BR-3: smoothed trend, rolling 4-quarter average.
WITH t AS (
    SELECT p.period_id, p.period_label, n.nationality,
           100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS unemployment_rate
    FROM fact_labor_force f
    JOIN dim_period p ON p.period_id = f.period_id
    JOIN dim_nationality n ON n.nationality_id = f.nationality_id
    GROUP BY p.period_id, p.period_label, n.nationality
)
SELECT period_id, period_label, nationality, unemployment_rate,
       AVG(unemployment_rate) OVER (
           PARTITION BY nationality ORDER BY period_id ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
       ) AS rolling_4q_avg
FROM t
ORDER BY period_id, nationality;

-- name: region_ranking_latest
-- BR-4: Saudi unemployment rate by region, ranked (latest quarter).
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_labor_force),
r AS (
    SELECT rg.region_name,
           100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS saudi_unemployment_rate
    FROM fact_labor_force f
    JOIN dim_region rg ON rg.region_id = f.region_id
    JOIN dim_nationality n ON n.nationality_id = f.nationality_id
    JOIN latest l ON f.period_id = l.pid
    WHERE n.nationality = 'Saudi'
    GROUP BY rg.region_name
)
SELECT region_name, saudi_unemployment_rate,
       RANK() OVER (ORDER BY saudi_unemployment_rate DESC) AS rank_highest
FROM r
ORDER BY rank_highest;

-- name: regions_above_national
-- BR-4: regions whose Saudi unemployment rate is above the Saudi national rate.
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_labor_force),
r AS (
    SELECT rg.region_name, SUM(f.labor_force) AS lf, SUM(f.unemployed) AS un
    FROM fact_labor_force f
    JOIN dim_region rg ON rg.region_id = f.region_id
    JOIN dim_nationality n ON n.nationality_id = f.nationality_id
    JOIN latest l ON f.period_id = l.pid
    WHERE n.nationality = 'Saudi'
    GROUP BY rg.region_name
),
nat AS (SELECT 100.0 * SUM(un) / NULLIF(SUM(lf), 0) AS national_rate FROM r)
SELECT r.region_name,
       100.0 * r.un / NULLIF(r.lf, 0) AS saudi_unemployment_rate,
       nat.national_rate AS saudi_national_rate,
       100.0 * r.un / NULLIF(r.lf, 0) - nat.national_rate AS gap_pp
FROM r CROSS JOIN nat
WHERE 100.0 * r.un / NULLIF(r.lf, 0) > nat.national_rate
ORDER BY gap_pp DESC;

-- name: gender_gap_latest
-- BR-5: Saudi unemployment by gender (latest quarter).
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_labor_force)
SELECT g.gender,
       100.0 * SUM(f.unemployed) / NULLIF(SUM(f.labor_force), 0) AS saudi_unemployment_rate
FROM fact_labor_force f
JOIN dim_gender g ON g.gender_id = f.gender_id
JOIN dim_nationality n ON n.nationality_id = f.nationality_id
JOIN latest l ON f.period_id = l.pid
WHERE n.nationality = 'Saudi'
GROUP BY g.gender
ORDER BY g.gender;

-- name: sector_share_latest
-- BR-6: share of total employment by sector (latest quarter).
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_employment_sector),
s AS (
    SELECT sec.sector_name, SUM(f.employed) AS employed
    FROM fact_employment_sector f
    JOIN dim_sector sec ON sec.sector_id = f.sector_id
    JOIN latest l ON f.period_id = l.pid
    GROUP BY sec.sector_name
)
SELECT sector_name, employed, 100.0 * employed / SUM(employed) OVER () AS share_pct
FROM s
ORDER BY employed DESC;

-- name: sector_saudization_latest
-- BR-7: Saudi share of employment within each sector (latest quarter).
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_employment_sector)
SELECT sec.sector_name,
       SUM(f.employed) AS total_employed,
       100.0 * SUM(CASE WHEN n.nationality = 'Saudi' THEN f.employed ELSE 0 END)
             / NULLIF(SUM(f.employed), 0) AS saudi_share_pct
FROM fact_employment_sector f
JOIN dim_sector sec ON sec.sector_id = f.sector_id
JOIN dim_nationality n ON n.nationality_id = f.nationality_id
JOIN latest l ON f.period_id = l.pid
GROUP BY sec.sector_name
ORDER BY saudi_share_pct DESC;

-- name: sector_growth_4yr
-- BR-6: employment growth per sector, latest quarter vs the same quarter 4 years earlier.
-- period_id = year*10 + quarter, so "4 years earlier" is period_id - 40.
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_employment_sector),
cur AS (
    SELECT sec.sector_name, SUM(f.employed) AS employed
    FROM fact_employment_sector f
    JOIN dim_sector sec ON sec.sector_id = f.sector_id
    WHERE f.period_id = (SELECT pid FROM latest)
    GROUP BY sec.sector_name
),
prev AS (
    SELECT sec.sector_name, SUM(f.employed) AS employed
    FROM fact_employment_sector f
    JOIN dim_sector sec ON sec.sector_id = f.sector_id
    WHERE f.period_id = (SELECT pid FROM latest) - 40
    GROUP BY sec.sector_name
)
SELECT c.sector_name, p.employed AS employed_4y_ago, c.employed AS employed_latest,
       100.0 * (c.employed - p.employed) / NULLIF(p.employed, 0) AS growth_pct
FROM cur c
JOIN prev p ON p.sector_name = c.sector_name
ORDER BY growth_pct DESC;

-- name: saudization_trend
-- BR-7: Saudi share of total employment over time.
SELECT p.period_id, p.period_label,
       100.0 * SUM(CASE WHEN n.nationality = 'Saudi' THEN f.employed ELSE 0 END)
             / NULLIF(SUM(f.employed), 0) AS saudi_share_pct
FROM fact_employment_sector f
JOIN dim_period p ON p.period_id = f.period_id
JOIN dim_nationality n ON n.nationality_id = f.nationality_id
GROUP BY p.period_id, p.period_label
ORDER BY p.period_id;

-- name: region_labor_force_share_latest
-- BR-8: each region's share of the national labour force (latest quarter).
WITH latest AS (SELECT MAX(period_id) AS pid FROM fact_labor_force),
r AS (
    SELECT rg.region_name, SUM(f.labor_force) AS labor_force
    FROM fact_labor_force f
    JOIN dim_region rg ON rg.region_id = f.region_id
    JOIN latest l ON f.period_id = l.pid
    GROUP BY rg.region_name
)
SELECT region_name, labor_force, 100.0 * labor_force / SUM(labor_force) OVER () AS share_pct
FROM r
ORDER BY labor_force DESC;
