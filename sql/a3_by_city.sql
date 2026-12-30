-- A3: What is SLA compliance in each city?
SELECT city,
       COUNT(*) AS delivered,
       SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct
FROM orders_clean
WHERE status = 'delivered'
GROUP BY city
ORDER BY city;
