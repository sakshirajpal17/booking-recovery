-- Symmetric rate decomposition: delta in blocked rate = mix + within-band changes.
-- Each component is in percentage points, evaluated before rounding.
WITH bins AS (
 SELECT period,CASE WHEN lead_days=0 THEN 'Same day' WHEN lead_days<3 THEN '1-2 days' ELSE '3-7 days' END AS lead,
        COUNT(*) AS n, AVG(blocked) AS rate FROM journeys GROUP BY period,lead
), shares AS (
 SELECT *,1.0*n/SUM(n) OVER(PARTITION BY period) AS share FROM bins
)
SELECT e.lead, e.n AS early_checks,l.n AS late_checks,
       ROUND(100*e.share,2) AS early_share_pct, ROUND(100*l.share,2) AS late_share_pct,
       ROUND(100*e.rate,2) AS early_blocked_pct, ROUND(100*l.rate,2) AS late_blocked_pct,
       ROUND(100*(l.share-e.share)*(e.rate+l.rate)/2,3) AS mix_pp,
       ROUND(100*(l.rate-e.rate)*(e.share+l.share)/2,3) AS within_pp,
       (l.share-e.share)*(e.rate+l.rate)/2 AS mix_rate_change,
       (l.rate-e.rate)*(e.share+l.share)/2 AS within_rate_change
FROM shares e JOIN shares l USING(lead) WHERE e.period='Early' AND l.period='Late'
ORDER BY CASE e.lead WHEN 'Same day' THEN 1 WHEN '1-2 days' THEN 2 ELSE 3 END;
