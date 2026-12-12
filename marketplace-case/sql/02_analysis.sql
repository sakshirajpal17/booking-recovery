-- Enroll each traveler at their first listing visit during eight complete weeks.
-- Return sessions and bookings remain in the source tables for 24h follow-up.
CREATE VIEW cohort AS
SELECT s.*, o.city,o.supplier,o.experience,o.option_name,
       date(s.local_day,'weekday 0','-6 days') AS week_start,
       CASE WHEN s.local_day < '2026-02-16' THEN 'Early' ELSE 'Late' END AS period
FROM sessions s JOIN options o USING(option_id)
WHERE s.is_index=1 AND s.local_day BETWEEN '2026-01-19' AND '2026-03-15';

-- One first explicit preference per index session, unaffected by reloads or retries.
CREATE TABLE requests AS
WITH ordered AS (
  SELECT e.*, ROW_NUMBER() OVER(PARTITION BY e.session_id ORDER BY e.ts_utc,e.event_id) AS rn
  FROM events e JOIN cohort c USING(session_id) WHERE e.kind='preferred_check'
)
SELECT c.*, e.event_id AS check_id,e.ts_utc AS checked_utc,e.slot_id,e.feed_ok,
       sl.service_day,sl.local_hour,sl.starts_utc,
       CAST(julianday(sl.service_day)-julianday(c.local_day) AS INTEGER) AS lead_days
FROM cohort c JOIN ordered e USING(session_id) JOIN slots sl USING(slot_id)
WHERE e.rn=1;
CREATE UNIQUE INDEX requests_session ON requests(session_id);

-- Same option fixes supplier, language/inclusions and displayed price in this simulation.
-- Compare every nearby departure with the last published state before the request.
CREATE TABLE candidates AS
SELECT r.session_id,sl.slot_id,sl.slot_id=r.slot_id AS preferred,
       ABS(sl.starts_utc-r.starts_utc)/60 AS minutes_away,
       CASE WHEN r.feed_ok THEN st.seats END AS seats,
       CASE WHEN r.feed_ok THEN st.is_open END AS is_open,
       sl.starts_utc >= r.checked_utc+900 AS before_cutoff,
       CASE WHEN r.feed_ok THEN st.is_open=1 AND st.seats>=r.party_size
                   AND sl.starts_utc>=r.checked_utc+900 END AS fits
FROM requests r JOIN slots sl ON sl.option_id=r.option_id AND sl.service_day=r.service_day
 AND sl.starts_utc BETWEEN r.starts_utc-5400 AND r.starts_utc+5400
JOIN stock st ON st.slot_id=sl.slot_id AND st.seq=(
  SELECT h.seq FROM stock h WHERE h.slot_id=sl.slot_id AND h.seq<r.check_id
  ORDER BY h.seq DESC LIMIT 1
);
CREATE INDEX candidates_session ON candidates(session_id,preferred);

CREATE TABLE journeys AS
WITH inventory AS (
  SELECT r.session_id,
         CASE WHEN r.feed_ok=0 THEN 'Unknown'
              WHEN p.is_open=0 THEN 'Closed'
              WHEN p.before_cutoff=0 THEN 'Past cutoff'
              WHEN p.seats=0 THEN 'Sold out'
              WHEN p.seats<r.party_size THEN 'Too few seats'
              ELSE 'Bookable' END AS first_status,
         CASE WHEN r.feed_ok THEN EXISTS (
           SELECT 1 FROM candidates a WHERE a.session_id=r.session_id AND a.preferred=0 AND a.fits=1
         ) END AS alternative_fits
  FROM requests r JOIN candidates p ON p.session_id=r.session_id AND p.preferred=1
), actions AS (
  SELECT r.session_id,
         MAX(e.kind='alternative_impression') AS alternative_seen,
         MAX(e.kind='alternative_check') AS alternative_checked,
         MAX(e.kind='retry_check') AS retried,
         MAX(e.kind='checkout_start') AS checkout,
         MAX(e.kind='payment_failed') AS payment_failed,
         MAX(e.kind='stock_changed') AS stock_changed
  FROM requests r JOIN events e ON e.session_id=r.session_id AND e.event_id>=r.check_id
  GROUP BY r.session_id
), recovery AS (
  SELECT r.session_id, MAX(b.booking_id IS NOT NULL) AS booked_24h,
         MAX(b.session_id=r.session_id) AS booked_same_session
  FROM requests r JOIN sessions s ON s.traveler_id=r.traveler_id
  LEFT JOIN bookings b ON b.session_id=s.session_id AND b.confirmed_utc>=r.checked_utc
    AND b.confirmed_utc<r.checked_utc+86400
  GROUP BY r.session_id
)
SELECT r.*,i.first_status,i.alternative_fits,
       i.first_status IN ('Sold out','Too few seats') AS blocked,
       r.lead_days=0 AS same_day,
       a.alternative_seen,a.alternative_checked,a.retried,a.checkout,a.payment_failed,a.stock_changed,
       COALESCE(rec.booked_same_session,0) AS booked_same_session,rec.booked_24h,
       CASE WHEN rec.booked_same_session=1 THEN 'Confirmed in session'
            WHEN a.stock_changed THEN 'Inventory changed at checkout'
            WHEN a.payment_failed THEN 'Payment failure'
            WHEN a.checkout THEN 'Checkout exit, no recorded error'
            WHEN a.alternative_checked THEN 'Alternative checked, no checkout'
            WHEN i.first_status='Bookable' THEN 'Bookable, no checkout'
            ELSE 'No checkout after first constraint or unknown' END AS session_outcome
FROM requests r JOIN inventory i USING(session_id)
JOIN actions a USING(session_id) JOIN recovery rec USING(session_id);
CREATE UNIQUE INDEX journeys_session ON journeys(session_id);
CREATE INDEX journeys_supplier ON journeys(city,supplier,blocked);
ANALYZE;
