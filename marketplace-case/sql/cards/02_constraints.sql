SELECT first_status AS first_check, COUNT(*) AS travelers,
       ROUND(100.0*COUNT(*)/(SELECT COUNT(*) FROM journeys),1) AS pct_of_checks,
       ROUND(100.0*AVG(booked_24h),1) AS booked_24h_pct, SUM(booked_24h) AS booked_24h
FROM journeys GROUP BY first_status ORDER BY travelers DESC;
