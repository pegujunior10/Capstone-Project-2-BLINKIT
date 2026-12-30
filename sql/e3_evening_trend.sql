-- E3 (X3): Does the weekly fall come from a rising Evening share, falling Evening compliance, or both?
WITH delivered AS (
    SELECT CAST(STRFTIME('%W', order_ts) AS INTEGER) - 43 AS week,
           CASE WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 19 AND 21 THEN 1 ELSE 0 END AS is_evening,
           CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END AS on_time
    FROM orders_clean
    WHERE status = 'delivered'
)
SELECT week,
       COUNT(*) AS delivered,
       SUM(is_evening) AS evening_orders,
       ROUND(100.0 * SUM(is_evening) / COUNT(*), 2) AS evening_share_pct,
       ROUND(100.0 * SUM(is_evening * on_time) / SUM(is_evening), 2) AS evening_compliance_pct,
       ROUND(100.0 * SUM((1 - is_evening) * on_time) / SUM(1 - is_evening), 2) AS other_compliance_pct,
       ROUND(100.0 * SUM(on_time) / COUNT(*), 2) AS compliance_pct
FROM delivered
GROUP BY week
ORDER BY week;
