-- B1: How does SLA compliance compare across the five day-parts?
WITH delivered AS (
    SELECT delivery_minutes,
           CAST(STRFTIME('%H', order_ts) AS INTEGER) AS order_hour
    FROM orders_clean
    WHERE status = 'delivered'
)
SELECT CASE
           WHEN order_hour BETWEEN 7 AND 10 THEN 'Morning'
           WHEN order_hour BETWEEN 11 AND 14 THEN 'Midday'
           WHEN order_hour BETWEEN 15 AND 18 THEN 'Afternoon'
           WHEN order_hour BETWEEN 19 AND 21 THEN 'Evening'
           WHEN order_hour BETWEEN 22 AND 23 THEN 'Night'
       END AS day_part,
       COUNT(*) AS orders,
       SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) / COUNT(*), 2) AS compliance_pct
FROM delivered
GROUP BY day_part
ORDER BY MIN(order_hour);
