-- The numerator counts each blocked traveler once, even across return visits.
WITH totals AS (
  SELECT COALESCE(SUM(booked_24h), 0) AS confirmed_24h, COUNT(*) AS blocked_travelers
  FROM journeys WHERE blocked = 1
)
SELECT CASE WHEN blocked_travelers = 0 THEN 'No blocked travelers'
            ELSE printf('%.2f%% (%,d / %,d)', 100.0 * confirmed_24h / blocked_travelers,
                        confirmed_24h, blocked_travelers) END AS kpi,
       confirmed_24h, blocked_travelers,
       ROUND(100.0 * confirmed_24h / NULLIF(blocked_travelers, 0), 2) AS pct_of_blocked
FROM totals;
