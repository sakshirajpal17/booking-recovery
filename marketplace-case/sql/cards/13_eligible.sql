-- Only travelers who were blocked at their first check enter the denominator.
WITH totals AS (
  SELECT COALESCE(SUM(alternative_fits), 0) AS eligible, COUNT(*) AS blocked_travelers
  FROM journeys WHERE blocked = 1
)
SELECT CASE WHEN blocked_travelers = 0 THEN 'No blocked travelers'
            ELSE printf('%.2f%% (%,d / %,d)', 100.0 * eligible / blocked_travelers,
                        eligible, blocked_travelers) END AS kpi,
       eligible, blocked_travelers,
       ROUND(100.0 * eligible / NULLIF(blocked_travelers, 0), 2) AS pct_of_blocked
FROM totals;
