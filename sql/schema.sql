CREATE VIEW opportunity_detail AS
SELECT o.*, a.sector, a.office_location, p.series, p.sales_price,
       t.manager, t.regional_office,
       o.deal_stage IN ('Won','Lost') AS is_closed,
       CASE WHEN o.deal_stage = 'Won' THEN o.close_value ELSE 0 END AS won_revenue,
       date_diff('day', o.engage_date, o.close_date) AS cycle_days
FROM sales_pipeline o
LEFT JOIN accounts a USING (account)
INNER JOIN products p USING (product)
INNER JOIN sales_teams t USING (sales_agent);
