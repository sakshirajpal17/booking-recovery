"""Generate the case from a fixed seed, build SQL marts, verify and export results."""

import argparse
import csv
import heapq
import itertools
import os
import random
import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CET = timezone(timedelta(hours=1))  # All simulated dates precede the spring DST change.
START = datetime(2026, 1, 19, tzinfo=CET)
DAY = 86400
HOURS = (9, 10, 11, 12, 13, 14, 15, 16)
# Fictional supplier, experience, city, traffic weight, typical seats and price.
CATALOG = [
    ("Rive Atelier", "Riverside gallery", "Paris", 28, 15, 24),
    ("Marais Walks", "Old quarter walk", "Paris", 14, 10, 32),
    ("Passage Studio", "Printmaking studio", "Paris", 8, 8, 38),
    ("Arco Guides", "Forum walking tour", "Rome", 24, 5, 30),
    ("Tevere Arts", "Sculpture gallery", "Rome", 17, 13, 25),
    ("Cortile Tours", "Courtyard tour", "Rome", 9, 9, 28),
]


def simulate(db, seed):
    rng = random.Random(seed)
    actions = []
    tie = itertools.count()

    def schedule(ts, action, *args):
        heapq.heappush(actions, (ts, next(tie), action, args))

    origin = int(START.timestamp())
    stock, slots, by_option_day, slot_by_key = {}, {}, {}, {}
    for i, (supplier, experience, city, weight, base, price) in enumerate(CATALOG):
        for variant, name in enumerate(("Standard", "Small group")):
            opt = i * 2 + variant + 1
            db.execute(
                "INSERT INTO options VALUES (?,?,?,?,?,?)",
                (opt, city, supplier, experience, name, price + 8 * variant),
            )
            for d in range(-8, 66):
                day = (START + timedelta(days=d)).date().isoformat()
                for hour in HOURS:
                    start = origin + d * DAY + hour * 3600
                    cap = max(2, base - 2 * variant + rng.randint(-2, 3))
                    enabled = int(rng.random() >= 0.018)
                    sid = len(slots) + 1
                    slots[sid] = (opt, d, hour, start, cap, enabled)
                    stock[sid] = cap
                    slot_by_key[opt, d, hour] = sid
                    by_option_day.setdefault((opt, d), []).append(sid)
                    db.execute(
                        "INSERT INTO slots VALUES (?,?,?,?,?,?)", (sid, opt, day, start, hour, cap)
                    )
                    db.execute(
                        "INSERT INTO stock VALUES (?,?,?,?,?,?)",
                        (sid, 0, origin - 30 * DAY, cap, enabled, "opening"),
                    )
                    # Other sales channels consume a portion of seats before departure.
                    for offset, frac in ((2 * DAY, 0.20), (DAY, 0.20), (0, 0.32)):
                        amount = int(cap * rng.uniform(0.25, 1.6) * frac)
                        if amount and enabled:
                            schedule(origin + d * DAY - offset + 5 * 3600, "external", sid, amount)

    for d in range(-8, 56):  # Warm up the inventory ledger before enrolling the cohort.
        for _ in range(rng.randint(530, 610)):
            ts = origin + d * DAY + rng.randint(6 * 3600, 20 * 3600)
            schedule(ts, "arrive", None, None, None, None)

    session_no = 0
    sessions = {}

    def bookable(sid, ts, party):
        return slots[sid][5] and slots[sid][3] >= ts + 900 and stock[sid] >= party

    for_seq = itertools.count(1)
    while actions:
        ts, _, action, args = heapq.heappop(actions)
        seq = next(for_seq)
        d = (ts - origin) // DAY
        if action in ("external", "confirm", "cancel"):
            if action == "external":
                sid, amount = args
                delta = -min(amount, stock[sid])
            else:
                sess, sid = args
                traveler, opt, party = sessions[sess]
                if action == "confirm":
                    if not bookable(sid, ts, party):
                        db.execute(
                            "INSERT INTO events VALUES (?,?,?,?,?,?)",
                            (seq, sess, ts, "stock_changed", sid, 1),
                        )
                        continue
                    db.execute(
                        "INSERT INTO bookings VALUES (?,?,?,?,?,?)", (sess, sess, sid, ts, None, party)
                    )
                    if rng.random() < 0.035 and slots[sid][3] > ts + 3600:
                        schedule(
                            rng.randint(ts + 60, min(ts + 2 * DAY, slots[sid][3] - 60)),
                            "cancel",
                            sess,
                            sid,
                        )
                    delta = -party
                else:
                    db.execute("UPDATE bookings SET canceled_utc=? WHERE booking_id=?", (ts, sess))
                    delta = party
            if delta:
                stock[sid] += delta
                db.execute(
                    "INSERT INTO stock VALUES (?,?,?,?,?,?)",
                    (sid, seq, ts, stock[sid], slots[sid][5], action),
                )
            continue

        if action == "arrive":
            traveler, opt, party, prior_slot = args
            session_no += 1
            sess = session_no
            first = traveler is None
            if first:
                traveler = sess
                group = rng.choices(range(6), weights=[x[3] for x in CATALOG])[0]
                opt = 2 * group + 1 + int(rng.random() < 0.24)
                party = rng.choices([1, 2, 3, 4, 5], [18, 47, 13, 17, 5])[0]
            sessions[sess] = (traveler, opt, party)
            db.execute(
                "INSERT INTO sessions VALUES (?,?,?,?,?,?,?)",
                (
                    sess,
                    traveler,
                    int(first),
                    ts,
                    (START + timedelta(days=d)).date().isoformat(),
                    opt,
                    party,
                ),
            )
            db.execute(
                "INSERT INTO events VALUES (?,?,?,?,?,?)", (seq, sess, ts, "listing_view", None, None)
            )
            if rng.random() < (0.77 if first else 0.90):
                hour_now = (ts - origin - d * DAY) / 3600
                same_day = 0.22 if d < 28 else 0.42
                lead = rng.choices(
                    [0, 1, 2, 3, 4, 5, 6, 7], [same_day, 0.19, 0.12] + [(0.69 - same_day) / 5] * 5
                )[0]
                if lead == 0 and hour_now > 15.55:
                    lead = 1
                valid_hours = [h for h in HOURS if lead or h >= hour_now + 0.42]
                if prior_slot and slots[prior_slot][0] == opt and slots[prior_slot][3] > ts + 1800:
                    sid = prior_slot
                else:
                    hour = rng.choices(
                        valid_hours, weights=[[9, 30, 14, 12, 9, 11, 8, 7][h - 9] for h in valid_hours]
                    )[0]
                    sid = slot_by_key[opt, d + lead, hour]
                schedule(ts + rng.randint(10, 55), "preferred_check", sess, sid)
            continue

        sess, sid = args
        traveler, opt, party = sessions[sess]
        feed_ok = int(rng.random() >= 0.012) if action.endswith("check") else None
        db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", (seq, sess, ts, action, sid, feed_ok))
        if action in ("preferred_check", "retry_check", "alternative_check"):
            usable = feed_ok and bookable(sid, ts, party)
            if usable and rng.random() < 0.70:
                schedule(ts + rng.randint(8, 90), "checkout_start", sess, sid)
            elif not usable and action == "preferred_check":
                near = [
                    s
                    for s in by_option_day[opt, slots[sid][1]]
                    if s != sid and abs(slots[s][3] - slots[sid][3]) <= 5400 and bookable(s, ts, party)
                ]
                if feed_ok and near and rng.random() < 0.34:
                    nearest = min(near, key=lambda s: (abs(slots[s][3] - slots[sid][3]), slots[s][3]))
                    schedule(ts + rng.randint(3, 20), "alternative_impression", sess, nearest)
                elif rng.random() < 0.27:
                    schedule(ts + rng.randint(10, 180), "retry_check", sess, sid)
                # A later visit can recover a booking on another option in the same city.
                if sess == traveler and rng.random() < 0.19:
                    other = rng.choice(range(1 if opt <= 6 else 7, 7 if opt <= 6 else 13))
                    schedule(ts + rng.randint(3600, 22 * 3600), "arrive", traveler, other, party, sid)
        elif action == "alternative_impression" and rng.random() < 0.72:
            schedule(ts + rng.randint(2, 20), "alternative_check", sess, sid)
        elif action == "checkout_start":
            draw = rng.random()
            if draw < 0.69:
                schedule(ts + rng.randint(10, 120), "confirm", sess, sid)
            elif draw < 0.75:
                schedule(ts + rng.randint(5, 35), "payment_failed", sess, sid)


def build(seed, destination):
    destination.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="case-", suffix=".sqlite", dir=destination)
    os.close(fd)
    try:
        db = sqlite3.connect(tmp)
        try:
            db.executescript((ROOT / "sql/01_schema.sql").read_text())
            simulate(db, seed)
            db.executescript((ROOT / "sql/02_analysis.sql").read_text())
            checks = db.execute((ROOT / "sql/03_checks.sql").read_text()).fetchall()
            failures = [(name, n) for name, n in checks if n]
            if failures or db.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError(f"Data checks failed: {failures}")
            db.commit()
            export = destination.parent / "analysis"
            export.mkdir(exist_ok=True)
            for query in sorted((ROOT / "sql/cards").glob("*.sql")):
                cur = db.execute(query.read_text())
                with (export / (query.stem + ".csv")).open("w", newline="") as out:
                    writer = csv.writer(out)
                    writer.writerow([c[0] for c in cur.description])
                    writer.writerows(cur)
            print(f"Passed {len(checks)} data checks and foreign key validation.")
        finally:
            db.close()
        os.replace(tmp, destination / "marketplace.sqlite")
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=73129)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args()
    build(args.seed, args.data_dir)
