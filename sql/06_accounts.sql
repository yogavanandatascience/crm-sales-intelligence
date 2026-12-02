WITH totals AS (
    SELECT coalesce(account,'Unassigned') AS segment, count(*) AS opportunities,
           count(*) FILTER (WHERE is_closed) AS closed,
           count(*) FILTER (WHERE deal_stage='Won') AS won,
           sum(won_revenue) AS won_revenue
    FROM opportunity_detail GROUP BY 1
)
SELECT *, round(100.0*won/nullif(closed,0),2) AS win_rate_pct,
       dense_rank() OVER (ORDER BY won_revenue DESC) AS revenue_rank
FROM totals ORDER BY revenue_rank, segment;
