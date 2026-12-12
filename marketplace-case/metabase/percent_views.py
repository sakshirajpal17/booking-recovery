"""Dashboard projections. Metabase formats each numeric measure as a percentage."""

import re

# Counts in the underlying analysis queries are available for auditing. Surface
# only dimensions, decision notes and rates in dashboard results and tooltips.
# Supply-gap shares include every qualifying traveler before a top-list cutoff.
SUPPLY_GAP = """(
    SELECT COUNT(*) FROM journeys
    WHERE blocked = 1 AND alternative_fits = 0 AND booked_24h = 0
)"""

# A date enters the recurrence denominator when anyone checked this departure.
CHECKED_DATES = """(
    SELECT city, supplier, experience, option_name, printf('%02d:00', local_hour) AS local_departure,
           COUNT(DISTINCT service_day) AS dates_checked
    FROM journeys GROUP BY city, supplier, experience, option_name, local_hour
) AS coverage USING (city, supplier, experience, option_name, local_departure)"""

VIEWS = {
    "01_funnel": """
        SELECT stage AS "Stage",
               1.0 * travelers / NULLIF(listing_visitors, 0) AS "Share of listing visitors (%)"
        FROM source ORDER BY CASE stage WHEN 'Viewed listing' THEN 1 WHEN 'Checked a preferred time' THEN 2
                                        WHEN 'Started checkout' THEN 3 WHEN 'Confirmed booking' THEN 4 END
    """,
    "02_constraints": """
        SELECT first_check AS "First check",
               1.0 * travelers / SUM(travelers) OVER () AS "Share of checks (%)",
               1.0 * booked_24h / travelers AS "Booked within 24h in group (%)"
        FROM source ORDER BY travelers DESC, first_check
    """,
    "03_recovery": """
        SELECT at_first_check AS "First check",
               1.0 * blocked_travelers / SUM(blocked_travelers) OVER () AS "Share of blocked travelers (%)",
               1.0 * saw_alternative / blocked_travelers AS "Saw nearby time (%)",
               1.0 * checked_alternative / blocked_travelers AS "Checked nearby time (%)",
               1.0 * booked_in_session / blocked_travelers AS "Booked on first visit (%)",
               1.0 * booked_24h / blocked_travelers AS "Booked within 24h (%)"
        FROM source ORDER BY at_first_check
    """,
    "04_suppliers": """
        SELECT city AS "City", supplier AS "Supplier",
               1.0 * blocked / checks AS "Blocked at first check (%)",
               1.0 * product_pool / NULLIF(SUM(product_pool) OVER (), 0) AS "Share of nearby-time opportunity (%)",
               1.0 * supply_pool / NULLIF(SUM(supply_pool) OVER (), 0) AS "Share of supply gap (%)",
               supply_pool AS "Affected travelers"
        FROM source ORDER BY supply_pool DESC, city, supplier
    """,
    "05_weekly": """
        SELECT week_start AS "Week starting", blocked_pct / 100.0 AS "Seat-constrained (%)",
               same_day_share_pct / 100.0 AS "Same-day requests (%)"
        FROM source ORDER BY week_start
    """,
    "06_outcomes": """
        SELECT session_outcome AS "First-visit outcome",
               1.0 * travelers / SUM(travelers) OVER () AS "Share of first checks (%)",
               1.0 * initially_bookable / travelers AS "Initially bookable (%)",
               1.0 * initially_seat_constrained / travelers AS "Initially seat-constrained (%)",
               1.0 * booked_24h / travelers AS "Booked within 24h in group (%)"
        FROM source ORDER BY travelers DESC, session_outcome
    """,
    "07_departures": f"""
        SELECT city AS "City", supplier AS "Supplier", experience AS "Experience",
               option_name AS "Option", local_departure AS "Local time", party AS "Party size",
               1.0 * no_fit_unbooked / NULLIF({SUPPLY_GAP}, 0) AS "Share of supply gap (%)",
               1.0 * affected_dates / dates_checked AS "Checked dates with unmet demand (%)"
        FROM source JOIN {CHECKED_DATES} ORDER BY no_fit_unbooked DESC, city, supplier, experience, option_name, local_departure, party
    """,
    "08_mix": """
        SELECT lead AS "Time before departure",
               early_share_pct / 100.0 AS "Early share of checks (%)",
               late_share_pct / 100.0 AS "Late share of checks (%)",
               early_blocked_pct / 100.0 AS "Early blocked in group (%)",
               late_blocked_pct / 100.0 AS "Late blocked in group (%)",
               mix_rate_change / NULLIF(SUM(mix_rate_change + within_rate_change) OVER (), 0) AS "Mix share of net change (%)",
               within_rate_change / NULLIF(SUM(mix_rate_change + within_rate_change) OVER (), 0) AS "Within-group share of net change (%)"
        FROM source ORDER BY CASE lead WHEN 'Same day' THEN 1 WHEN '1-2 days' THEN 2 ELSE 3 END
    """,
    "09_cities": """
        SELECT city AS "City", 1.0 * blocked / checks AS "Blocked at first check (%)",
               1.0 * product_pool / NULLIF(product_pool + supply_pool, 0) AS "Nearby time fits (%)",
               1.0 * supply_pool / NULLIF(product_pool + supply_pool, 0) AS "No nearby time fits (%)"
        FROM source ORDER BY city
    """,
    "10_window_sensitivity": """
        SELECT '±' || max_minutes_either_side || ' min' AS "Time window",
               1.0 * fit / NULLIF(blocked, 0) AS "Nearby time fits (%)",
               1.0 * fit_unbooked / NULLIF(blocked, 0) AS "Nearby time fits and unbooked at 24h (%)"
        FROM source ORDER BY max_minutes_either_side
    """,
    "11_pilot": """
        SELECT 1.0 * booked_24h / NULLIF(eligible, 0) AS "A · Booked within 24h (%)",
               suggestion_result AS "B · Nearby-time suggestion",
               1.0 * saw_nearby_time / NULLIF(eligible, 0) AS "A · Saw a nearby time (%)",
               1.0 * unseen_and_unbooked / NULLIF(eligible, 0) AS "A · No suggestion seen and no booking (%)"
        FROM source
    """,
    "12_blocked": """
        SELECT 1.0 * blocked_travelers / NULLIF(checked_travelers, 0) AS "Seat shortage (%)" FROM source
    """,
    "13_eligible": """
        SELECT 1.0 * eligible / NULLIF(blocked_travelers, 0) AS "Nearby time fits (%)" FROM source
    """,
    "14_recovered": """
        SELECT 1.0 * confirmed_24h / NULLIF(blocked_travelers, 0) AS "Booked within 24h (%)" FROM source
    """,
    "15_period": """
        SELECT period AS "Period", 1.0 * blocked / checks AS "Blocked at first check (%)"
        FROM source ORDER BY period
    """,
    "16_priority": f"""
        SELECT city AS "City", supplier AS "Supplier", experience AS "Experience", option_name AS "Option",
               local_departure AS "Local time",
               1.0 * unbooked_24h / NULLIF({SUPPLY_GAP}, 0) AS "Share of supply gap (%)",
               1.0 * unbooked_24h / blocked_without_fit AS "Unbooked at 24h in group (%)",
               1.0 * service_dates / dates_checked AS "Checked dates with unmet demand (%)"
        FROM source JOIN {CHECKED_DATES} ORDER BY unbooked_24h DESC, city, supplier, experience, option_name, local_departure
    """,
    "17_interventions": """
        SELECT action AS "Action",
               1.0 * travelers / NULLIF(unbooked, 0) AS "Share of blocked and unbooked (%)",
               next_step AS "Next step"
        FROM source ORDER BY travelers DESC, action
    """,
}


def rate_names(key):
    return re.findall(r'AS "([^"]+ \(%\))"', VIEWS[key])
