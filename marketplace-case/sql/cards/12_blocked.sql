-- One first preferred-time check per traveler.
WITH totals AS (
  SELECT COALESCE(SUM(blocked), 0) AS blocked_travelers, COUNT(*) AS checked_travelers
  FROM journeys
)
SELECT CASE WHEN checked_travelers = 0 THEN 'No first checks'
            ELSE printf('%.2f%% (%,d / %,d)', 100.0 * blocked_travelers / checked_travelers,
                        blocked_travelers, checked_travelers) END AS kpi,
       blocked_travelers, checked_travelers,
       ROUND(100.0 * blocked_travelers / NULLIF(checked_travelers, 0), 2) AS pct_of_checked
FROM totals;
