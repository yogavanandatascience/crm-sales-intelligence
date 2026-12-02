SELECT product, regional_office, count(*) AS closed,
       count(*) FILTER (WHERE deal_stage='Lost') AS lost,
       round(100.0*lost/closed,2) AS loss_rate_pct
FROM opportunity_detail WHERE is_closed GROUP BY 1,2
HAVING count(*) >= 20 ORDER BY lost DESC, product, regional_office;
