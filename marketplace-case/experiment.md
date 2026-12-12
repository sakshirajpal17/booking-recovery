# Pilot brief · Show the nearest bookable time

**Decision owner** · Booking product manager, with Marketplace Operations observing supplier load.  
**Question** · Does a traveler who hits a seat constraint become more likely to make a confirmed marketplace booking if the calendar immediately shows a nearby bookable departure?

## Who enters the experiment

Enroll on the first explicit request that is sold out or short of seats for the party and has a suitable alternative. Compute eligibility on the server before randomization in both arms. A suitable alternative is the same experience option, local date and price, within 90 minutes either side, with enough seats for the whole party and at least 15 minutes before departure. Exclude supplier closures, feed errors and expired slots. A production version should additionally check ticket/guest-type counts, accessibility requirements and booking cutoffs configured by the supplier.

Assign travelers 50/50 at first eligibility using a stable hashed traveler ID, stratified by city. Keep the assignment on return visits and log exposure separately. Count every enrolled traveler in their assigned arm even if the card fails to render. If anonymous identifiers cannot survive a return visit, quantify identity coverage before sizing the test.

| Control | Treatment |
|---|---|
| Existing calendar navigation with manual exploration of other departures. | At the unavailable selection, display the nearest qualifying time, its local start and full party price. Break equal-distance ties by earlier start. Let the traveler select it or continue browsing. Recheck inventory before checkout. |

## What to measure

- **Primary** · Share of all randomized eligible travelers with any confirmed marketplace booking from assignment through the next 24 hours. Each traveler contributes 0 or 1. Count bookings on other times, options and later visits. The absolute treatment-minus-control difference estimates incremental bookings per eligible traveler.
- **Diagnostic events** · Log the assignment, requested slot, inventory version, candidate slot, recommendation impression, alternative check, checkout start and confirmation. Compare unique impressions, alternative selections and checkout rates per eligible traveler.
- **Guardrails** · Track supplier cancellations and refunds within seven days of booking per randomized traveler. Report cancellations per booking as a secondary view. Monitor failed confirmations per checkout attempt and latency on the availability response. Review margin per eligible traveler before rollout if costs or product mix change.
- **Inventory competition** · Both arms can compete for the last seats. Monitor alternative-slot sell-through and displacement of other travelers. If capacity is routinely exhausted, follow with a randomized switchback across supplier and service-date groups. Individual-level assignment alone cannot establish total marketplace lift under strong displacement.

## Sample size and launch rule

The simulated eligibility rate is 4,199 travelers in eight weeks, about 525 per week. The control planning baseline is 701 / 4,199 = 16.69%. A two-sided independent-proportions calculation at 5% significance and 80% power needs about **2,595 travelers per arm** to detect a **3 percentage point** absolute increase to 19.69%. For a 2 percentage point increase the estimate rises to 5,715 per arm. These are planning assumptions. Replace baseline and volume with production measurements before launch.

At simulated throughput the 3-point design needs about ten weeks of enrollment plus one day of conversion follow-up and seven days for cancellation maturity after the last qualifying booking. Fix the horizon in advance and check assignment balance and event completeness before the readout. Review safety or reliability incidents during the run. Avoid repeatedly testing efficacy while enrolling.

Read out the absolute difference, 95% confidence interval and bookings per 1,000 eligible travelers. Proposed go/no-go criteria are a lower confidence bound above zero, commercially worthwhile expected gain after implementation/support cost, and acceptable guardrails. Agree on costs and guardrail tolerances with Operations before launch. A wide interval spanning both zero and the target gain leaves the decision unresolved. Three percentage points is an assumed design target, not a measured effect.

## The competing supply decision

In the simulation, 457 travelers remained unbooked after finding neither their preferred time nor a nearby fit for Arco Guides' standard 10 a.m. tour, across 56 service dates. Ask whether the constraint reflects sell-through, contractual allocation or a hard guide/venue cap. If extra seats are feasible, pilot small releases on comparable randomized service dates. Measure net fulfilled bookings and contribution after incremental guide costs across adjacent departures, including displacement from other slots. Stage the pilots on separate inventory or dates so their effects can be interpreted.
