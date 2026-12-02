SELECT date_trunc('quarter', engage_date)::DATE AS engagement_quarter,
       count(*) AS engaged, count(*) FILTER (WHERE is_closed) AS closed,
       count(*) FILTER (WHERE deal_stage='Won') AS won,
       round(100.0*won/nullif(closed,0),2) AS closed_win_rate_pct,
       count(*) FILTER (WHERE NOT is_closed) AS still_open
FROM opportunity_detail WHERE engage_date IS NOT NULL GROUP BY 1 ORDER BY 1;
