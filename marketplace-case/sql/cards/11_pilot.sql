SELECT COUNT(*) AS eligible, SUM(alternative_seen) AS saw_nearby_time,
       SUM(1-alternative_seen) AS no_impression, SUM(booked_24h) AS booked_24h,
       ROUND(100.0*AVG(booked_24h),2) AS baseline_pct,
       SUM((1-alternative_seen)*(1-booked_24h)) AS unseen_and_unbooked,
       ROUND(COUNT(*)/8.0,1) AS eligible_per_week,
       'Awaiting randomized test' AS suggestion_result
FROM journeys WHERE blocked=1 AND alternative_fits=1;
