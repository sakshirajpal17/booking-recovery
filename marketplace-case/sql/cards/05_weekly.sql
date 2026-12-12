SELECT week_start, ROUND(100.0*AVG(blocked),2) AS blocked_pct,
       ROUND(100.0*AVG(same_day),2) AS same_day_share_pct
FROM journeys GROUP BY week_start ORDER BY week_start;
