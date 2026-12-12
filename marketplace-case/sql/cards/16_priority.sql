SELECT city,supplier,experience,option_name,printf('%02d:00',local_hour) AS local_departure,
       COUNT(*) AS blocked_without_fit, SUM(1-booked_24h) AS unbooked_24h,
       COUNT(DISTINCT CASE WHEN booked_24h=0 THEN service_day END) AS service_dates
FROM journeys WHERE blocked=1 AND alternative_fits=0
GROUP BY city,supplier,experience,option_name,local_hour ORDER BY unbooked_24h DESC,city,supplier
LIMIT 10;
