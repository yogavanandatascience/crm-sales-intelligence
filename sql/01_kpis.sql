SELECT count(*) AS opportunities,
       count(*) FILTER (WHERE deal_stage='Won') AS won,
       count(*) FILTER (WHERE deal_stage='Lost') AS lost,
       count(*) FILTER (WHERE NOT is_closed) AS open_opportunities,
       round(100.0 * won/nullif(won+lost,0),2) AS win_rate_pct,
       round(100.0 * lost/nullif(won+lost,0),2) AS loss_rate_pct,
       sum(won_revenue) AS won_revenue,
       round(avg(close_value) FILTER (WHERE deal_stage='Won'),2) AS avg_won_deal
FROM opportunity_detail;
