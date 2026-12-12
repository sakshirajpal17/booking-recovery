SELECT city,COUNT(*) AS checks,SUM(blocked) AS blocked,ROUND(100*AVG(blocked),1) AS blocked_pct,
       SUM(blocked*alternative_fits*(1-booked_24h)) AS product_pool,
       SUM(blocked*(1-alternative_fits)*(1-booked_24h)) AS supply_pool
FROM journeys GROUP BY city ORDER BY product_pool DESC;
