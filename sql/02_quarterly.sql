WITH quarters AS (
    SELECT date_trunc('quarter', close_date)::DATE AS quarter,
           count(*) AS closed, count(*) FILTER (WHERE deal_stage='Won') AS won,
           sum(won_revenue) AS won_revenue
    FROM opportunity_detail WHERE is_closed GROUP BY 1
), comparison AS (
    SELECT *, lag(won_revenue) OVER (ORDER BY quarter) AS previous_revenue
    FROM quarters
)
SELECT *, round(100.0 * (won_revenue-previous_revenue)/nullif(previous_revenue,0),2) AS qoq_pct
FROM comparison ORDER BY quarter;
