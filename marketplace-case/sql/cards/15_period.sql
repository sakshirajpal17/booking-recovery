SELECT period,COUNT(*) AS checks,SUM(blocked) AS blocked,ROUND(100.0*AVG(blocked),2) AS blocked_pct
FROM journeys GROUP BY period ORDER BY period;
