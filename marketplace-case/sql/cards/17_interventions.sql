-- These are disjoint groups observed after 24h. The share measures reach, not uplift.
WITH totals AS (
  SELECT COUNT(*) AS unbooked, COUNT(CASE WHEN alternative_fits = 1 THEN 1 END) AS with_fit
  FROM journeys WHERE blocked = 1 AND booked_24h = 0
), methods AS (
  SELECT 'Suggest a nearby time' AS action, with_fit AS travelers, unbooked,
         'Pilot a calendar suggestion using seats already available.' AS next_step FROM totals
  UNION ALL
  SELECT 'Investigate extra supplier seats', unbooked - with_fit, unbooked,
         'Check whether extra seats can be supplied profitably.' FROM totals
)
SELECT action, travelers, unbooked,
       ROUND(100.0 * travelers / NULLIF(unbooked, 0), 2) AS share_of_unbooked,
       next_step
FROM methods ORDER BY travelers DESC, action;
