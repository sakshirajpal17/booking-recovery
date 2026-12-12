SELECT city,supplier,experience,option_name,printf('%02d:00',local_hour) AS local_departure,
       CASE WHEN party_size>=4 THEN '4-5' WHEN party_size=3 THEN '3' ELSE '1-2' END AS party,
       COUNT(*) AS no_fit_unbooked, COUNT(DISTINCT service_day) AS affected_dates
FROM journeys WHERE blocked=1 AND alternative_fits=0 AND booked_24h=0
GROUP BY city,supplier,experience,option_name,local_hour,party ORDER BY no_fit_unbooked DESC,city,supplier
LIMIT 12;
