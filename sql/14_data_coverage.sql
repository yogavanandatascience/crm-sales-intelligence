SELECT deal_stage, count(*) AS opportunities,
       count(*) FILTER (WHERE account IS NULL) AS missing_account,
       count(*) FILTER (WHERE engage_date IS NULL) AS missing_engage_date,
       count(*) FILTER (WHERE close_date IS NULL) AS missing_close_date,
       count(*) FILTER (WHERE close_value IS NULL) AS missing_close_value
FROM opportunity_detail GROUP BY 1 ORDER BY 1;
