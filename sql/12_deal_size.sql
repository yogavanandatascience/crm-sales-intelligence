SELECT product, count(*) AS wins, median(close_value) AS median_usd,
       quantile_cont(close_value,0.25) AS p25_usd,
       quantile_cont(close_value,0.75) AS p75_usd
FROM opportunity_detail WHERE deal_stage='Won' GROUP BY 1 ORDER BY median_usd DESC;
