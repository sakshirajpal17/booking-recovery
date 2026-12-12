PRAGMA foreign_keys=ON;
CREATE TABLE options (
  option_id INTEGER PRIMARY KEY, city TEXT NOT NULL, supplier TEXT NOT NULL,
  experience TEXT NOT NULL, option_name TEXT NOT NULL, price_eur INTEGER NOT NULL
);
CREATE TABLE slots (
  slot_id INTEGER PRIMARY KEY, option_id INTEGER NOT NULL REFERENCES options,
  service_day TEXT NOT NULL, starts_utc INTEGER NOT NULL, local_hour INTEGER NOT NULL,
  capacity INTEGER NOT NULL CHECK(capacity >= 0), UNIQUE(option_id, starts_utc)
);
CREATE TABLE sessions (
  session_id INTEGER PRIMARY KEY, traveler_id INTEGER NOT NULL, is_index INTEGER NOT NULL,
  started_utc INTEGER NOT NULL, local_day TEXT NOT NULL, option_id INTEGER NOT NULL REFERENCES options,
  party_size INTEGER NOT NULL CHECK(party_size BETWEEN 1 AND 5)
);
CREATE TABLE events (
  event_id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES sessions,
  ts_utc INTEGER NOT NULL, kind TEXT NOT NULL, slot_id INTEGER REFERENCES slots,
  feed_ok INTEGER
);
-- A single global sequence resolves event/stock ordering even within the same second.
CREATE TABLE stock (
  slot_id INTEGER NOT NULL REFERENCES slots, seq INTEGER NOT NULL, ts_utc INTEGER NOT NULL,
  seats INTEGER NOT NULL CHECK(seats >= 0), is_open INTEGER NOT NULL,
  reason TEXT NOT NULL, PRIMARY KEY(slot_id, seq)
) WITHOUT ROWID;
CREATE TABLE bookings (
  booking_id INTEGER PRIMARY KEY, session_id INTEGER UNIQUE NOT NULL REFERENCES sessions,
  slot_id INTEGER NOT NULL REFERENCES slots, confirmed_utc INTEGER NOT NULL,
  canceled_utc INTEGER, party_size INTEGER NOT NULL
);
CREATE INDEX events_session_kind ON events(session_id,kind,event_id);
CREATE INDEX sessions_traveler ON sessions(traveler_id);
CREATE INDEX slots_nearby ON slots(option_id, service_day, starts_utc);
CREATE INDEX bookings_slot_time ON bookings(slot_id,confirmed_utc);
