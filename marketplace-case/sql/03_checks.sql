-- Every result is an error count and must be zero.
SELECT 'one index visit per traveler' AS test,COUNT(*) AS violations FROM (
  SELECT traveler_id FROM sessions GROUP BY traveler_id HAVING SUM(is_index)<>1)
UNION ALL SELECT 'one journey per explicit preference',ABS(
 (SELECT COUNT(DISTINCT e.session_id) FROM events e JOIN cohort c USING(session_id) WHERE kind='preferred_check')
 -(SELECT COUNT(*) FROM journeys))
UNION ALL SELECT 'one preferred candidate per request',COUNT(*) FROM (
 SELECT r.session_id FROM requests r LEFT JOIN candidates c ON c.session_id=r.session_id
 GROUP BY r.session_id HAVING SUM(c.preferred) IS NOT 1)
UNION ALL SELECT 'event timestamps respect global order',COUNT(*) FROM (
 SELECT ts_utc,LAG(ts_utc) OVER(ORDER BY event_id) AS prior FROM events) WHERE ts_utc<prior
UNION ALL SELECT 'unknown inventory excluded from fit and blocked',COUNT(*) FROM journeys
 WHERE feed_ok=0 AND (first_status<>'Unknown' OR alternative_fits IS NOT NULL OR blocked=1)
UNION ALL SELECT 'opening and closing stock within capacity',COUNT(*) FROM stock JOIN slots USING(slot_id)
 WHERE seats>capacity OR seats<0
UNION ALL SELECT 'all confirmations consume exactly party seats',COUNT(*) FROM (
 SELECT h.*,LAG(seats) OVER(PARTITION BY slot_id ORDER BY seq) AS prior FROM stock h) h
 WHERE reason='confirm' AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.slot_id=h.slot_id
 AND b.confirmed_utc=h.ts_utc AND b.party_size=h.prior-h.seats)
UNION ALL SELECT 'bookings reconcile with confirmation ledger',ABS(
 (SELECT COUNT(*) FROM bookings)-(SELECT COUNT(*) FROM stock WHERE reason='confirm'))
UNION ALL SELECT 'bookings follow matching checkout',COUNT(*) FROM bookings b WHERE NOT EXISTS (
 SELECT 1 FROM events e WHERE e.session_id=b.session_id AND e.slot_id=b.slot_id
 AND e.kind='checkout_start' AND e.ts_utc<=b.confirmed_utc)
UNION ALL SELECT 'same-session confirmation requires checkout and 24h booking',COUNT(*) FROM journeys
 WHERE booked_same_session>checkout OR booked_same_session>booked_24h
UNION ALL SELECT 'alternative impression requires eligible alternative',COUNT(*) FROM journeys
 WHERE alternative_seen=1 AND alternative_fits IS NOT 1
UNION ALL SELECT 'alternate check follows impression',COUNT(*) FROM journeys WHERE alternative_checked>alternative_seen
UNION ALL SELECT 'all blocked travelers assigned to one pool',COUNT(*) FROM journeys
 WHERE blocked=1 AND alternative_fits IS NULL
UNION ALL SELECT 'cohort spans eight weeks',ABS(8-COUNT(DISTINCT week_start)) FROM journeys;
