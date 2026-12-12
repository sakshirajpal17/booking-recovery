SELECT session_outcome, COUNT(*) AS travelers,
       SUM(CASE WHEN first_status='Bookable' THEN 1 ELSE 0 END) AS initially_bookable,
       SUM(blocked) AS initially_seat_constrained,
       SUM(booked_24h) AS booked_24h
FROM journeys GROUP BY session_outcome ORDER BY travelers DESC;
