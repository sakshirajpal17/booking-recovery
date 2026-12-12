-- All stages use the same denominator: first listing visitors in the selected cohort.
WITH stages(step, stage, travelers) AS (
  SELECT 1, 'Viewed listing', COUNT(*) FROM cohort
  UNION ALL SELECT 2, 'Checked a preferred time', COUNT(*) FROM journeys
  UNION ALL SELECT 3, 'Started checkout', COALESCE(SUM(checkout), 0) FROM journeys
  UNION ALL SELECT 4, 'Confirmed booking', COALESCE(SUM(booked_same_session), 0) FROM journeys
), counts AS (
  SELECT *, MAX(CASE WHEN step = 1 THEN travelers END) OVER () AS listing_visitors
  FROM stages
)
SELECT stage, travelers, listing_visitors,
       ROUND(100.0 * travelers / NULLIF(listing_visitors, 0), 2) AS pct_of_cohort
FROM counts ORDER BY step;
