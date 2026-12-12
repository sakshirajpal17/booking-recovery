# Booking Recovery — What happens when a traveler’s preferred time is full?

A traveler picks an experience, chooses a time, and finds too few seats for their party. Could the marketplace still help them book that day?

This independent portfolio project explores that question using **31,902 simulated listing visitors** in Paris and Rome over eight weeks. Python generates booking events and inventory updates. SQL reconstructs what was available when each traveler checked. Metabase shows where a calendar change could help and where suppliers would need to add seats.

**Decision in brief.** Test a nearby-time suggestion for travelers who can switch departures. Investigate extra seats with Arco Guides for those who cannot. The distinction matters: among travelers still unbooked after a seat shortage, **46.37%** had a suitable alternative and **53.63%** had none.

[Booking funnel](#where-do-bookings-drop-off) · [Product opportunity](#could-a-calendar-change-help) · [Supplier priorities](#where-should-operations-start) · [Method](#how-the-analysis-works)

## Where do bookings drop off?

![First visit funnel. Of all listing visitors, 100% viewed a listing, 77.10% checked a time, 36.24% started checkout and 24.94% confirmed.](marketplace-case/booking-funnel.png)

Every bar starts from the same **31,902 listing visitors**. The last bar means roughly one in four booked on their first visit. Two points in this journey call for different investigations.

| Point in the journey | What the events showed |
| --- | --- |
| Checking availability | Of 24,598 travelers who checked a time, 5,827 found it sold out and 2,643 found some seats but too few for their party. Together they made up **34.43%** of first checks. |
| Starting checkout | Of 11,562 checkout starts, 7,956 confirmed, 710 recorded a payment failure, four encountered an inventory change, and 2,892 ended without a recorded error. The event trail cannot tell us why those travelers left. |

## Could a calendar change help?

Follow the **8,470 travelers** who hit a seat shortage. Within 24 hours, 927 booked somewhere in the marketplace, including on return visits. The other 7,543 form the two groups below.

![Of blocked travelers still unbooked, 46.37% had a nearby time and 53.63% had none.](assets/recovery-paths.png)

At the moment of the first check, **4,199** travelers had a nearby departure that fit. Only **1,453** saw one on screen and **1,052** checked it. That gap between what the marketplace could offer and what travelers actually saw is the reason to test a calendar change.

| A · Current calendar | B · Proposed calendar |
| --- | --- |
| Travelers can explore other times manually. **16.69%** of eligible travelers booked within 24 hours in the simulation. | Immediately show the nearest qualifying departure and full party price. **Awaiting test.** |

**How to decide.** Randomly assign eligible travelers equally across A and B within each city. Measure any confirmed booking within 24 hours for everyone assigned. At the simulated volume, detecting a three-percentage-point improvement would take about ten weeks of enrollment. Check cancellations, failed confirmations, margin and whether bookings simply displaced other travelers before rolling out. [Experiment design](marketplace-case/experiment.md)

## Where should operations start?

![Arco Guides accounted for 2,058 of 4,045 travelers in the supply gap, followed by Rive Atelier with 1,030.](assets/suppliers.png)

**Start with Arco Guides’ standard 10 a.m. Forum tour in Rome.** That departure alone accounted for **457 unbooked travelers across 56 service dates**, including 149 parties of four or five. Ask whether the limit came from the seat allocation, guide availability or a venue cap. If extra seats are feasible, pilot them on comparable service dates and measure additional fulfilled bookings after costs.

## Why did availability seem worse later?

![Eight weekly observations show a jump in same-day requests and seat shortages in mid-February.](assets/weekly-demand.png)

Seat shortages rose from **32.25%** of checks in the first four weeks to **36.62%** in the last four. During the same period, same-day requests grew from **14.99%** to **29.00%** of checks. Same-day travelers were especially likely to encounter a shortage.

Splitting checks by how far ahead the traveler checked explains the apparent contradiction: the shift toward shorter lead times contributed **+10.10 percentage points** to the overall shortage rate, while changes within the lead-time groups offset **5.73 points**. The net rise was **4.37 points**. This describes the change in the observed mix. Establishing its cause would require further evidence.

## How the analysis works

1. **Generate the marketplace.** A seeded Python simulation creates sessions, preferred-time checks, inventory updates, checkout events and confirmations for fictional suppliers. The eight-week cohort begins January 19, 2026.
2. **Choose each traveler’s first visit and first preferred-time check.** A listing visitor who never checks a time stays in the funnel. Repeat checks and return visits cannot inflate first-check demand.
3. **Reconstruct availability at that instant.** SQL retrieves the most recent inventory update before the check. A qualifying alternative has the same option, date and price, enough seats for the entire party, a start within 90 minutes either side and at least 15 minutes before departure. Closures and unknown feed responses are tracked separately.
4. **Follow the traveler for 24 hours.** Join confirmations by traveler so another time, another option or a return visit can count as recovery. Group the remaining unbooked travelers by whether a suitable alternative existed when they first checked.
5. **Validate the result.** SQL checks verify one first journey per checked traveler, event ordering, stock within capacity and seats consumed per booking. The dashboard verifier compares Metabase results with SQLite for Paris, Rome and both cities combined.

**Sensitivity check.** Hourly departures gave identical reach at ±60 and ±90 minutes. At ±120 minutes, 5,247 travelers qualified, up from 4,199. Seat availability measures feasibility. Travelers’ willingness to switch still needs testing.

**Explore the dashboard.** *Booking recovery* follows the funnel and calendar opportunity. *Supplier priorities* ranks unmet demand, with affected-traveler counts on hover. *Funnel diagnostics* covers inventory responses, checkout outcomes and timing assumptions. [Three-tab preview](marketplace-case/dashboard-preview.pdf) · [Decision memo](marketplace-case/decision-memo.pdf)

## How the project is organised

| Location | Contents |
| --- | --- |
| [Technical README](marketplace-case/README.md) | Definitions, simulation assumptions and reproduction instructions |
| [Python build](marketplace-case/build.py) and [SQLite database](marketplace-case/data/marketplace.sqlite) | Reproducible event generator and ready-to-query dataset |
| [SQL](marketplace-case/sql/) | Schema, traveler journeys, validation checks and card queries |
| [Analysis exports](marketplace-case/analysis/) | CSV results for checking the figures behind each card |
| [Metabase setup](marketplace-case/metabase/) | Dashboard provisioning, visualization settings and verification |

---

## How to run it yourself

For a quick look, open the dashboard PDF above. To use city filters and supplier tooltips, start Docker with Compose installed and run these commands from the repository root using Python 3.9 or later.

```sh
cd marketplace-case
docker compose up -d
python3 metabase/provision.py
python3 metabase/verify.py
```

Open the local dashboard URL printed by the provisioning script. The SQLite database is included. To regenerate the simulated data, run `python3 build.py` from the same directory.

---

## A note on the data

The travelers, suppliers and reservations are fictional. The analysis counts each traveler once at their first preferred-time check and uses the inventory state recorded before that check. A later booking counts as recovery even if the traveler returned on another visit. These rules make it possible to distinguish an unavailable departure from a traveler leaving checkout.
