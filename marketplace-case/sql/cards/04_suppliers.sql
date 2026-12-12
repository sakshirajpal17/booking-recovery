-- Opportunity counts are exposure pools. A traveler can only enter one pool.
WITH summary AS (
 SELECT city,supplier,COUNT(*) AS checks,SUM(blocked) AS blocked,
        SUM(blocked*alternative_fits) AS nearby_fit,
        SUM(blocked*booked_24h) AS recovered_24h,
        SUM(blocked*alternative_fits*(1-booked_24h)) AS product_pool,
        SUM(blocked*(1-alternative_fits)*(1-booked_24h)) AS supply_pool
 FROM journeys GROUP BY city,supplier
)
SELECT city,supplier,checks,blocked,ROUND(100.0*blocked/checks,1) AS blocked_pct,
       nearby_fit,recovered_24h,product_pool,supply_pool,
       DENSE_RANK() OVER (ORDER BY product_pool DESC) AS product_rank,
       DENSE_RANK() OVER (ORDER BY supply_pool DESC) AS supply_rank
FROM summary ORDER BY product_rank,city,supplier;
