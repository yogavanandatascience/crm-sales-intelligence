# CRM Sales Pipeline & Revenue Intelligence

Independent analytics portfolio project for the fictional MavenTech hardware business. The project helps sales managers review closed-deal performance, compare sales teams and products, and identify segments for follow-up.

![Executive dashboard with verified CRM KPIs and quarterly trends](docs/dashboard_preview.png)

[Sales team screenshot](docs/dashboard-sales-team.png) · [Pipeline and opportunities screenshot](docs/dashboard-pipeline.png)

[View the sales-cycle and deal-size statistical chart](docs/sales_distributions.png).

The extract contains **8,800 opportunities**, with **$10,005,534 in won deal value** and a **63.15% closed-deal win rate**. Q4 won value fell **6.03%** from Q3. The median sales cycle was **57 days for wins** and **14 days for losses**. See the [executive report](docs/executive_report.md) for segment findings and management actions.

## Source and model

Maven Analytics credits data.world and lists the dataset as Public Domain. This build uses the original challenge archive as mirrored by a participant. The current dataset landing page displays a different record count from the challenge. [Maven Data Playground](https://mavenanalytics.io/data-playground/crm-sales-opportunities) · [Maven Sales Challenge](https://status.mavenanalytics.io/challenges/maven-sales-challenge) · [Public archive mirror](https://github.com/Pitruder/Maven-Sales-Challenge)

| CSV / table | Rows | Grain and relationship |
| --- | ---: | --- |
| sales_pipeline | 8,800 | One row per opportunity ID |
| accounts | 85 | One row per account name, optionally referenced by opportunities |
| products | 7 | One row per product, required on each opportunity |
| sales_teams | 35 | One row per representative, required on each opportunity |
| data_dictionary | 21 | Source field definitions |

```mermaid
erDiagram
    ACCOUNTS o|--o{ SALES_PIPELINE : account
    PRODUCTS ||--o{ SALES_PIPELINE : product
    SALES_TEAMS ||--o{ SALES_PIPELINE : sales_agent
```

Raw CSV → pandas schema, type, key and stage checks → cleaned CSV and DuckDB tables → SQL reporting tables → Tableau CSV, Plotly HTML, Excel and statistical charts.

Dates and monetary fields are parsed explicitly. The 1,480 pipeline occurrences of `GTXPro` are mapped to the catalog’s `GTX Pro`. The account sector spelling `technolgy` is corrected. Open-stage nulls remain null. A left join retains opportunities with missing accounts. Primary key constraints, foreign-key checks and independent pandas-to-SQL revenue reconciliation protect the opportunity grain.

## KPI definitions

| KPI | Definition |
| --- | --- |
| Total opportunities | Count of unique opportunity IDs across all stages |
| Closed opportunities | Won plus Lost |
| Win and loss rates | Outcome count divided by closed count |
| Won deal value | Sum of close values only for Won records, in USD |
| Average deal size | Mean close value across Won records |
| Sales cycle | Calendar days from engagement to close, split by outcome |
| Quarterly growth | Close-quarter won value relative to the preceding quarter |
| Sales region | Representative’s regional office |
| Engagement cohort | Recorded engagement quarter with observed status and closed-only win rate |

The source includes one stage per opportunity and lacks stage-transition history, booking-to-cash data, forecasts, and loss reasons. Q1 has substantially fewer closed records than later quarters. The stage funnel shows the observed distribution, and engagement cohorts can have different follow-up time. Deal-size histograms and sales-cycle medians, IQR and percentiles describe observed distributions.

## Reproduce locally

Tested on Apple Silicon with Python 3.14 and the pinned dependencies. Run from the repository directory.

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip --disable-pip-version-check --no-cache-dir install -r requirements.txt
mkdir -p data/raw
curl -fL 'https://raw.githubusercontent.com/Pitruder/Maven-Sales-Challenge/main/CRM%2BSales%2BOpportunities.zip' -o data/raw/maven-crm.zip
shasum -a 256 data/raw/maven-crm.zip
unzip -n data/raw/maven-crm.zip -d data/raw
.venv/bin/python pipeline.py
.venv/bin/python -m unittest discover -s tests -v
```

Verify that the archive SHA-256 matches `f7d1a04f2651dd8c0a2d01d2e9c161438983dde01db47c3d8ba6e774012d01a1` before extracting. If you already have the five source files, skip the download and place `accounts.csv`, `products.csv`, `sales_teams.csv`, `sales_pipeline.csv`, and `data_dictionary.csv` directly in `data/raw/`.

## Review the outputs

| Path | Use |
| --- | --- |
| `output/dashboard.html` | Open in a browser for three interactive pages. Plotly loads offline. |
| `output/crm_sales_report.xlsx` | Open in Excel or Numbers for formatted KPI tables and three charts. |
| `output/crm.duckdb` | Query the underlying tables, the opportunity view and 14 materialized reporting tables. |
| `output/tableau/` | Import an aggregate CSV as its own data source, or use the opportunity detail file as a single-grain fact. |
| `data/clean/`, `output/source_profile.csv` | Inspect the cleaned source tables, row counts, types and missing values. |
| `sql/` | Review the view definition and 14 queries covering joins, CTEs, subqueries, windows, ranking, dates and growth. |

Publication uses an empty GitHub repository created by the owner. After reviewing the local commit and ignored paths, run `git remote add origin https://github.com/USERNAME/crm-sales-intelligence.git` and `git push -u origin main`. The local database, raw and cleaned files, reports and environment are ignored. The aggregated statistical visual and executive memo are versioned.

[Interview guide](INTERVIEW_GUIDE.md) · [Résumé bullets](resume_bullets.md)
