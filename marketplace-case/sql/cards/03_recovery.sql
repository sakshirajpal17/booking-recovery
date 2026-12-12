SELECT CASE alternative_fits WHEN 1 THEN 'Nearby time fits' ELSE 'No nearby time fits' END AS at_first_check,
       COUNT(*) AS blocked_travelers, SUM(alternative_seen) AS saw_alternative,
       SUM(alternative_checked) AS checked_alternative,
       SUM(booked_same_session) AS booked_in_session, SUM(booked_24h) AS booked_24h,
       SUM(1-booked_24h) AS unbooked_24h
FROM journeys WHERE blocked=1 GROUP BY alternative_fits ORDER BY alternative_fits DESC;
