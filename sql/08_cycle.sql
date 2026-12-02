SELECT deal_stage, count(*) AS sample_size, round(avg(cycle_days),2) AS mean_days,
       median(cycle_days) AS median_days, quantile_cont(cycle_days,0.9) AS p90_days
FROM opportunity_detail WHERE is_closed GROUP BY 1 ORDER BY 1;
