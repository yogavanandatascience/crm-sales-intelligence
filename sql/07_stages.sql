SELECT deal_stage, count(*) AS opportunities,
       round(100.0*count(*)/sum(count(*)) OVER (),2) AS share_pct
FROM opportunity_detail GROUP BY 1
ORDER BY CASE deal_stage WHEN 'Prospecting' THEN 1 WHEN 'Engaging' THEN 2 WHEN 'Won' THEN 3 ELSE 4 END;
