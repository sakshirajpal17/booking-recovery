# Marketplace Availability and Booking Funnel

**SQL · Python · Metabase | Independent portfolio case using simulated data**

When a traveler cannot book a preferred departure, should the marketplace surface a nearby time or ask the supplier to release seats? This project reconstructs the inventory a traveler could book, follows them through checkout and return visits, and identifies the audience for each intervention.

[Read the one-page decision memo](decision-memo.pdf) · [View the three dashboard tabs](dashboard-preview.pdf) · [Read the experiment brief](experiment.md) · [Inspect the SQL](sql/02_analysis.sql)

## Findings

Over eight weeks, 31,902 travelers viewed a listing. Of this original cohort, 24,598 checked a preferred departure (77.10%), 11,562 started checkout (36.24%) and 7,956 confirmed a booking on their first visit (24.94%). The separate 24-hour outcome includes bookings on a later visit.

| First preferred-time check | Travelers | Share of checked travelers |
|---|---:|---:|
| Bookable for the whole party | 15,377 | 62.5% |
| Sold out | 5,827 | 23.7% |
| Some seats left, too few for the party | 2,643 | 10.7% |
| Supplier closed the departure | 433 | 1.8% |
| Unknown inventory response | 318 | 1.3% |

**Product decision.** Of the 8,470 seat-constrained travelers, 4,199 had a qualifying nearby time. Only 1,453 saw one and 1,052 checked it. Within 24 hours, 701 of the 4,199 booked somewhere in the marketplace. The other 3,498 define a pool for investigation. Of these, 2,580 had no recorded alternative impression. Test a suggestion in the calendar across both cities. Eligibility includes all 4,199, since a production experiment cannot know at assignment who will eventually book.

**Supply decision.** The other 4,271 had no qualifying nearby time. Of these, 226 booked within 24 hours, leaving 4,045 unbooked. Fictional supplier Arco Guides accounted for 2,058 of the 4,045. Its standard 10 a.m. departure accounted for 457 across 56 service dates, including 149 parties of four or five. Investigate the reason for the allocation and whether extra seats can be supplied profitably. The product test can begin once instrumentation is ready. A capacity test depends on supplier feasibility.

**Checkout diagnosis.** Of 11,562 travelers who started checkout, 7,956 confirmed, 710 had a recorded payment failure, four hit an inventory change, and 2,892 exited without a recorded error. These four categories reconcile to all checkout starts. A silent exit identifies where the event trail ends. Its cause requires more evidence. [Session outcomes](analysis/06_outcomes.csv)

**Why the rate changed.** The seat-constrained share of checks rose from 32.25% in the first four weeks to 36.62% in the last four. Same-day requests rose from 14.99% to 29.00% of checks. Across three lead-time groups, a symmetric rate decomposition attributes +10.10 percentage points to the changing demand mix and −5.73 points to changes within groups. The net is +4.37 points. This decomposition describes the movement. It cannot establish why the underlying rates changed. [Lead-time decomposition](sql/cards/08_mix.sql)

**Sensitivity.** The hourly schedule gives identical results at ±60 and ±90 minutes. Widening the window to ±120 minutes raises eligible reach from 4,199 to 5,247. A broader set of feasible slots says little about willingness to change plans. Test acceptance before changing the product rule. [Sensitivity results](analysis/10_window_sensitivity.csv)

## Reproduce the case

Python 3.9+ with SQLite window-function support runs the entire data build using the standard library. The included SQLite file already contains the validated dataset. From the extracted project directory:

```sh
python3 build.py
sqlite3 -header -column data/marketplace.sqlite < sql/cards/03_recovery.sql
sqlite3 -header -column data/marketplace.sqlite < sql/03_checks.sql
```

The default seed is 73129. The build creates a new database in a temporary file, validates it, replaces the case database, and exports the card results to CSV. To explore a different seed without replacing the published case, use a separate output location, e.g. `python3 build.py --seed 817 --data-dir ./scenario/data`. The adjacent `scenario/analysis` directory receives its own exports. The memo and experiment baseline refer to the default seed.

### Open the Metabase dashboard

Docker Compose runs a dedicated local Metabase instance with the SQLite dataset mounted read-only. The first launch downloads the pinned image. The following commands are for a local copy of the project:

```sh
docker compose up -d
python3 metabase/provision.py
python3 metabase/verify.py
```

Open the localhost read-only URL printed by the provisioning script. The editor credentials are generated locally in `.local-login.json` with owner-only permissions. Keep this file with the local instance. The persistent Docker volume holds dashboard and question metadata. Running the script again updates the existing questions. `docker compose stop` pauses the service and `docker compose start` resumes it.

| Dashboard tab | Question it answers |
|---|---|
| Booking recovery | How many travelers were constrained, how many could switch time, and how many already booked? |
| Supplier priorities | Where are the largest pools by city, supplier, departure and party size? |
| Funnel diagnostics | What did the first check return, how did checkout end, and how sensitive are the conclusions to timing assumptions? |

Use the City filter to compare Paris and Rome. Every displayed rate and the order of the supplier priorities recalculate for the selected city. The dashboard verifier runs all saved questions with all cities, Paris and Rome and compares returned values with local SQLite.

Dashboard measures use percentages throughout, including chart labels and the calendar baseline. Hover a supplier bar to see the number of travelers who had no nearby fit and remained unbooked at 24 hours. Raw counts are also available in the analysis exports. The shortage rate uses everyone who checked a time. Nearby availability and 24-hour recovery both use everyone who initially hit a seat shortage. Each funnel stage uses all first listing visitors.

Among the 7,543 blocked travelers still unbooked after 24 hours, 3,498 (46.37%) had a nearby fit and 4,045 (53.63%) had none. These shares size the audiences for a time suggestion and a supplier capacity review. In the proposed calendar experiment, A is the current calendar (701 of 4,199 eligible travelers booked, or 16.69%). B would immediately show a suitable time. B’s conversion and the difference between the two versions remain unmeasured.

## Measurement contract

| Measure | Definition |
|---|---|
| Cohort | One first listing session per simulated traveler from 19 Jan through 15 Mar 2026, using destination-local dates. An eight-day warm-up populates inventory. Return visits and confirmations after the enrollment window are processed through follow-up. |
| Explicit demand | A preferred slot, option and party size recorded by a preferred-time check. Browsers without a check enter only the first funnel stage. Refreshes and return visits never inflate exposure counts. |
| First inventory state | Latest stock version strictly before the first check's global sequence number. An open departure with zero seats is sold out. A positive quantity below party size is a partial shortage. Closure, cutoff and feed errors have separate definitions. |
| Suitable nearby time | Another departure for the same option, local date and price, within 90 minutes either side. It must be open, at least 15 minutes in the future and able to take the full party. Option price is constant in this simulation. |
| Alternative impression | An event that a nearby time was displayed. Its existence in the inventory ledger alone does not establish that the traveler saw it. |
| Primary seat-constraint rate | First checks returning sold out or too few seats divided by all explicit first checks, including closures and unknowns. The inventory card shows the share of checks with an unknown response. |
| Recovery | Any confirmed marketplace reservation by the same traveler in the half-open interval from first check to 24 hours later. The booking can be for another option and can occur on a return visit. Later cancellations remain counted in confirmed bookings and are a separate guardrail. |
| Product and supply pools | Both require an initial seat constraint and no 24h booking. An eligible nearby time places a traveler in the product pool. No eligible nearby time places them in the supply pool. The counts estimate reach, and incremental effects require a test. |

The simulated traveler identity is stable across sessions. Inventory is managed per option and departure. The project does not estimate preferences of travelers who could not express a time in the UI. A real instrumented flow would need to capture date/time search intent before hiding unavailable slots. Time flexibility, alternative suppliers, different prices, mixed ticket types and access requirements can all change real eligibility.

## Audit the implementation

| File or relation | What to inspect |
|---|---|
| `build.py` | Seeded demand, chronological action queue, capacity, external sales, reservations, cancellations, retries, payment failures and later visits. |
| `sql/01_schema.sql` | Raw tables for options, departures, sessions, events, stock versions and bookings. Timestamps use UTC Unix seconds. Both cities are on CET during the simulated period. |
| `sql/02_analysis.sql` | First-check window function, event-time inventory lookup, nearby candidates and one outcome row per index traveler with a check. |
| `sql/03_checks.sql` | Fourteen checks covering grain, time order, inventory bounds, booking debits, checkout ordering, missing inventory, recovery and cohort coverage. Foreign keys are checked separately. |
| `sql/cards/` and `analysis/` | Underlying analysis queries and corresponding CSVs, including counts for auditing. The percentage-only dashboard queries are assembled in `metabase/percent_views.py` and `metabase/provision.py`. |
| `experiment.md` | Assignment, eligibility, primary outcome, guardrails, sample size and inventory competition. |

The simulator varies supplier capacity, traffic, booking lead time and manual alternative discovery. It increases the propensity for shorter lead times in the second half. The simulation processes shared stock chronologically, so each booking and cancellation affects subsequent travelers. Checkout propensity and alternative discovery were chosen for the exercise. The results demonstrate how the analysis works and how a decision could be made with production data. They are not estimates of Headout behavior.

**Three journeys to inspect.** In the default seed, traveler 4732 requested two seats at 10 a.m. in Paris and found zero. The 9 a.m. departure had five and the 11 a.m. had one. They checked 9 a.m. and confirmed it. Traveler 4896 needed four seats for Arco Guides at 10 a.m. All three nearby departures had zero, and they remained unbooked. Traveler 5063 found only one seat for a party of two, then confirmed on a different option in return session 5210 that afternoon. A session-only metric would miss that recovery.

```sql
SELECT j.session_id, j.party_size, s.local_hour, c.preferred, c.seats, c.fits,
       j.alternative_seen, j.booked_same_session, j.booked_24h
FROM journeys j JOIN candidates c USING(session_id) JOIN slots s ON s.slot_id=c.slot_id
WHERE j.session_id IN (4732, 4896, 5063)
ORDER BY j.session_id, s.local_hour;
```

**Query performance.** The stock table's primary key is `(slot_id, seq)`. SQLite can seek to the last version before a particular check and stop at the first hit. Run the following plan and inspect its primary-key search. Joining each check to every preceding stock change and ranking the resulting rows would expand the intermediate dataset.

```sql
EXPLAIN QUERY PLAN
SELECT seq FROM stock
WHERE slot_id=2300 AND seq<99999
ORDER BY seq DESC LIMIT 1;
```

## Application wording

**Marketplace Availability and Booking Funnel (SQL, Python, Metabase)**

- Reconstructed availability at the time of 24.6K simulated booking requests across two cities, distinguishing sold-out departures, insufficient party capacity and checkout exits.
- Built a Metabase dashboard to rank supplier gaps and identified 4,199 travelers with a bookable nearby time. Designed an A/B test using 24-hour confirmed bookings as the primary metric.

The marketplace structure draws on the public description of option-level inventory, open/closed slots and seat quantities. All project data and supplier names are synthetic. [Headout inventory documentation](https://hub-help.headout.com/hc/en-us/articles/8399411281053-Managing-availability-and-inventory) · [Headout Product Analyst role](https://jobs.ashbyhq.com/headout/12182874-e512-405c-8851-13931a5b4c69)
