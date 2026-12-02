# CRM Sales Intelligence interview guide

## Two-minute walkthrough

I built an independent analysis for a fictional B2B hardware company whose sales managers needed a consistent view of revenue, conversion and pipeline outcomes. I used the public Maven Sales Challenge extract, which has 8,800 opportunities and three dimensions for accounts, products and sales representatives. I used pandas to parse dates and values, validate keys and stage coverage, and standardize the 1,480 instances where the opportunity product name did not match the catalog spelling.

I loaded the cleaned tables into DuckDB and built a one-row-per-opportunity view. Required product and representative joins are inner joins and the account join is left because some open deals lack account names. I reconciled the resulting row count and won deal value against source records and used SQL to build 14 reporting cuts. The portfolio includes an offline Plotly dashboard, an Excel workbook, Tableau-ready CSVs and automated checks.

In the extract, 4,238 out of 6,711 closed deals were won, giving a 63.15% win rate and roughly $10 million in won deal value. Q4 fell 6.03% from Q3. I would review how deal volume and product mix changed, and sample short-cycle losses because the median lost cycle is 14 days while the median won cycle is 57. This is descriptive. The extract records a single stage per opportunity, so it supports stage counts and engagement cohorts but cannot show the route an opportunity took between stages.

## Technical walkthrough

- **Business objective:** Enable regular reviews of won deal value, conversion, sales team performance and the segments with the greatest loss volumes.
- **Data:** `sales_pipeline` is the fact table keyed by opportunity ID. `sales_teams`, `accounts` and `products` each have one row per natural key. `data_dictionary` documents the source fields.
- **ETL:** Read the five CSVs, trim strings, preserve blanks as nulls, parse dates and numeric fields, normalize known aliases, validate types and relationships, load DuckDB, execute scripted SQL, reconcile outputs and generate reports.
- **Representative SQL:** `01_kpis.sql` uses conditional aggregation. `02_quarterly.sql` uses a CTE, close-quarter aggregation, and `LAG`. `10_lost_segments.sql` uses `HAVING` for a minimum denominator. `11_above_average_accounts.sql` uses a scalar subquery. `13_manager.sql` ranks within each office.
- **Statistics:** Group counts and rates, closed cycle median and P90, and won deal quartiles and a log-scale histogram. These describe spread and skew. Groups have different product and account mixes.
- **Verified findings:** 63.15% closed win rate, $10,005,534 won deal value, 6.03% Q4 sequential decline, 35.09% revenue share from GTX Pro, and 57 versus 14 median days to close Won versus Lost. West led won value at $3,568,647.
- **Recommendations:** Review quarter-to-quarter mix and volume, audit GTX Basic losses in West and MG Advanced losses in Central, and sample quick losses for qualification or process issues.
- **Limits:** Only one stage per opportunity, absent prospecting dates and loss reasons, variable cohort follow-up, and limited evidence for seasonality. The source contains fictitious company data.

## Practice questions

1. **Why divide by closed deals?** Won divided by Won plus Lost measures outcomes among decided deals. Report open volume separately to show unresolved work.
2. **Why use a left join to accounts?** Open opportunities can lack an account. The left join preserves them and makes reporting coverage visible.
3. **How did you detect the product mismatch?** I compared distinct product keys in the pipeline against the catalog and counted the unmatched values. I mapped the observed alias to the existing catalog product and reran key checks.
4. **How did you ensure joins did not multiply revenue?** The dimension keys are unique, the view retains one row per opportunity, and independent CSV totals and reporting totals agree.
5. **Does close value measure realized revenue?** It is the source value for a won opportunity. In this report it represents won deal value. Collections, accounting recognition and future pipeline values are unavailable.
6. **How does quarterly growth work?** Group closed records by close quarter, sum won amounts, retrieve the prior quarter total with `LAG`, then divide the difference by that total when nonzero.
7. **Why report both the median and P90?** The median shows a typical cycle and P90 shows how long the slowest tenth take to reach. These reveal differences that means alone can obscure.
8. **What does the funnel actually show?** A stage count from the extract. It cannot estimate stage-to-stage conversion without transition history.
9. **Does West outperform Central?** West leads won value and Central has higher closed volume. Assess opportunity mix, sample size, deal size and win rates before evaluating teams.
10. **What would you add with more data?** Dated stage transitions for time-in-stage and conversion, standardized loss reasons, explicit snapshot dates, targets and finance reconciliation.
