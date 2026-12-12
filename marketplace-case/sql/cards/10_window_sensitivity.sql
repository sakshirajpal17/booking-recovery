-- Each row re-evaluates the same blocked travelers at the moment of first check.
WITH windows(minutes) AS (VALUES (30),(60),(90),(120)), possible AS (
 SELECT j.session_id, ABS(s.starts_utc-j.starts_utc)/60 AS minutes_away
 FROM journeys j JOIN slots s ON s.option_id=j.option_id AND s.service_day=j.service_day
  AND s.slot_id<>j.slot_id AND ABS(s.starts_utc-j.starts_utc)<=7200
  AND s.starts_utc>=j.checked_utc+900
 JOIN stock h ON h.slot_id=s.slot_id AND h.seq=(
   SELECT h2.seq FROM stock h2 WHERE h2.slot_id=s.slot_id AND h2.seq<j.check_id
   ORDER BY h2.seq DESC LIMIT 1)
 WHERE j.blocked=1 AND h.seats>=j.party_size AND h.is_open=1
), nearest AS (
 SELECT session_id, MIN(minutes_away) AS minutes_away FROM possible GROUP BY session_id
)
SELECT w.minutes AS max_minutes_either_side,COUNT(*) AS blocked,
       SUM(CASE WHEN n.minutes_away<=w.minutes THEN 1 ELSE 0 END) AS fit,
       SUM(CASE WHEN n.minutes_away<=w.minutes AND j.booked_24h=0 THEN 1 ELSE 0 END) AS fit_unbooked
FROM windows w CROSS JOIN journeys j LEFT JOIN nearest n USING(session_id)
WHERE j.blocked=1 GROUP BY w.minutes ORDER BY w.minutes;
