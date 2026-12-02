WITH totals AS (
    SELECT account, sum(won_revenue) AS won_revenue
    FROM opportunity_detail WHERE deal_stage='Won' AND account IS NOT NULL GROUP BY 1
)
SELECT * FROM totals WHERE won_revenue > (SELECT avg(won_revenue) FROM totals)
ORDER BY won_revenue DESC, account;
