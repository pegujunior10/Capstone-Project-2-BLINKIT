-- A3: How does SLA compliance move from week 1 to week 4?
-- STRFTIME('%W') returns 44 to 47 for these dates, so subtracting 43 gives weeks 1 to 4.
SELECT CAST(STRFTIME('%W', order_ts) AS INTEGER) - 43 AS week,
       COUNT(*) AS delivered,
       SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct
FROM orders_clean
WHERE status = 'delivered'
GROUP BY week
ORDER BY week;
