SELECT manager, regional_office, count(*) AS opportunities,
       count(*) FILTER (WHERE deal_stage='Won') AS wins, sum(won_revenue) AS won_revenue,
       dense_rank() OVER (PARTITION BY regional_office ORDER BY sum(won_revenue) DESC) AS regional_rank
FROM opportunity_detail GROUP BY 1,2 ORDER BY regional_office, regional_rank, manager;
