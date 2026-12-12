"""Create or refresh the dashboard in the case study's dedicated local Metabase."""

import json
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from percent_views import VIEWS, rate_names

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:3318"
SITE = "Marketplace case study"
DATABASE = "Simulated timed-entry marketplace"
COLLECTION = "Marketplace availability case study"
DASH = "Marketplace availability and booking recovery · Simulated data"
EMAIL = "analyst@example.test"
LOGIN = ROOT / ".local-login.json"
SESSION = None
TABS = ["Booking recovery", "Supplier priorities", "Funnel diagnostics"]
# Key, title, chart, tab, x, y, width, height, description.
CARDS = [
    (
        "12_blocked",
        "Travelers blocked by seat availability",
        "scalar",
        0,
        0,
        0,
        8,
        3,
        "Travelers blocked at their first preferred-time check, divided by all travelers who checked.",
    ),
    (
        "13_eligible",
        "Nearby departure fits the party",
        "scalar",
        0,
        8,
        0,
        8,
        3,
        "Blocked at the preferred departure. Another same-option time fits within 90 minutes.",
    ),
    (
        "14_recovered",
        "Blocked travelers who booked within 24h",
        "scalar",
        0,
        16,
        0,
        8,
        3,
        "Blocked travelers with any confirmation within 24 hours, divided by all initially blocked travelers.",
    ),
    (
        "01_funnel",
        "From first listing visit to confirmed booking",
        "row",
        0,
        0,
        3,
        15,
        7,
        "Each percentage uses the original listing-view cohort in the selected city. Confirmations are from the first visit.",
    ),
    (
        "05_weekly",
        "Seat constraints and same-day demand by week (%)",
        "line",
        0,
        15,
        3,
        9,
        7,
        "Both series use all explicit first checks as their denominator. Weeks begin on Monday.",
    ),
    (
        "17_interventions",
        "Which action fits travelers still unbooked after 24 hours?",
        "table",
        0,
        0,
        10,
        24,
        4,
        "Among travelers who were blocked and still unbooked at 24 hours, each share shows which action could reach them.",
    ),
    (
        "03_recovery",
        "What happened after the first seat constraint?",
        "table",
        0,
        0,
        14,
        24,
        4,
        "Group share uses all initially blocked travelers. The other rates use only travelers in that row. Seeing a nearby time means it appeared on screen.",
    ),
    (
        "11_pilot",
        "Baseline for the alternative-time experiment",
        "table",
        0,
        0,
        18,
        24,
        3,
        "A is the observed booking baseline among eligible travelers. B would automatically display the nearest bookable time. Its conversion rate and incremental effect require a randomized test.",
    ),
    (
        "09_cities",
        "Opportunity pools by city",
        "table",
        1,
        0,
        0,
        24,
        4,
        "Blocked uses all first checks in the city. The two nearby-time shares split that city’s blocked travelers who remained unbooked at 24 hours.",
    ),
    (
        "04_suppliers",
        "Which suppliers account for the most unbooked demand?",
        "bar",
        1,
        0,
        4,
        24,
        6,
        "Blocked uses each supplier’s first checks. The other columns show its share of each opportunity across the selected cities. Both opportunities include only blocked travelers still unbooked at 24 hours.",
    ),
    (
        "16_priority",
        "Departures for supplier follow-up",
        "table",
        1,
        0,
        10,
        24,
        9,
        "Supply-gap share uses all blocked travelers in the selection with no nearby time and no booking within 24 hours. The unbooked rate uses travelers blocked without a nearby time at that departure. Date coverage uses service dates on which anyone checked the departure.",
    ),
    (
        "07_departures",
        "Party sizes affected at constrained departures",
        "table",
        1,
        0,
        19,
        24,
        10,
        "Each group is a share of the entire selected supply gap, including departures outside this list. A supply gap means blocked, no nearby time and still unbooked at 24 hours. Date coverage uses all service dates on which anyone checked the departure.",
    ),
    (
        "02_constraints",
        "Inventory at the first explicit check",
        "table",
        2,
        0,
        0,
        12,
        6,
        "The first percentage uses all first checks. The booking rate uses travelers who received that inventory response.",
    ),
    (
        "06_outcomes",
        "How each index session ended",
        "table",
        2,
        0,
        6,
        24,
        7,
        "First-check share uses all travelers who checked a time. The other rates use travelers with that first-visit outcome. Booking within 24 hours includes return visits.",
    ),
    (
        "15_period",
        "Seat constraints by four-week period",
        "table",
        2,
        12,
        0,
        12,
        6,
        "Early period starts January 19. Late period starts February 16.",
    ),
    (
        "08_mix",
        "How lead time contributed to the change",
        "table",
        2,
        0,
        18,
        24,
        5,
        "The first pair shows when travelers checked. The second pair shows how often travelers in each lead-time group were blocked. The last two columns divide each group’s contribution by the overall change from early to late. A positive share contributed to the change. A negative share offset it. These shares sum to 100% across all groups and both columns.",
    ),
    (
        "10_window_sensitivity",
        "How the definition of a nearby time affects reach",
        "table",
        2,
        0,
        13,
        24,
        5,
        "Both shares use all initially blocked travelers. A nearby time must fit the party on the same date and option, at the same price and within the booking cutoff.",
    ),
]


def api(method, path, payload=None):
    headers = {"Content-Type": "application/json"}
    if SESSION:
        headers["X-Metabase-Session"] = SESSION
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(URL + "/api/" + path, method=method, headers=headers, data=data)
    try:
        with urlopen(req, timeout=120) as res:
            raw = res.read()
            return json.loads(raw) if raw else None
    except HTTPError as e:
        raise RuntimeError(f"{method} {path} returned {e.code}: {e.read(1600).decode()}") from e


def login():
    global SESSION
    for _ in range(90):
        try:
            if api("GET", "health").get("status") == "ok":
                break
        except (RuntimeError, URLError):
            pass
        time.sleep(2)
    else:
        raise SystemExit("Start the dedicated service with docker compose up -d.")
    props = api("GET", "session/properties")
    if not LOGIN.exists():
        if props.get("has-user-setup") or not props.get("setup-token"):
            raise SystemExit("The existing local instance requires its original .local-login.json.")
        with os.fdopen(os.open(LOGIN, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
            json.dump({"email": EMAIL, "password": secrets.token_urlsafe(28) + "A1!"}, f)
    cred = json.loads(LOGIN.read_text())
    if not props.get("has-user-setup") and props.get("setup-token"):
        res = api(
            "POST",
            "setup",
            {
                "token": props["setup-token"],
                "prefs": {"site_name": SITE, "allow_tracking": False},
                "user": {**cred, "first_name": "Demo", "last_name": "Analyst"},
            },
        )
    else:
        res = api("POST", "session", {"username": cred["email"], "password": cred["password"]})
    SESSION = res["id"]


def city_sql(key):
    # Put the optional filter inside the source subquery so all denominators and ranks
    # are recalculated for the selected city. The unfiltered SQL is executable in SQLite.
    source = (ROOT / "sql/cards" / (key + ".sql")).read_text().strip().rstrip(";")
    view = f"WITH source AS (\n{source}\n)\n{VIEWS[key].strip()}"
    return re.sub(
        r"\b(FROM|JOIN|CROSS JOIN) (journeys|cohort)\b",
        lambda m: m[1] + " (SELECT * FROM " + m[2] + " WHERE 1=1 [[AND city={{city}}]])",
        view,
        flags=re.IGNORECASE,
    )


def visualization(key, chart):
    rates = rate_names(key)
    settings = {
        "column_settings": {
            json.dumps(["name", name], separators=(",", ":")): {"number_style": "percent", "decimals": 2}
            for name in rates
        }
    }
    if chart == "scalar":
        settings["scalar.field"] = rates[0]
    if key == "01_funnel":
        settings.update({
            "graph.dimensions": ["Stage"],
            "graph.metrics": rates,
            "graph.colors": ["#287D73"],
            "graph.show_values": True,
            "graph.x_axis.axis_enabled": True,
            "graph.y_axis.axis_enabled": False,
        })
    if key == "04_suppliers":
        settings.update({
            "graph.dimensions": ["Supplier"],
            "graph.metrics": ["Share of supply gap (%)"],
            "graph.show_values": True,
            "graph.tooltip_columns": [
                json.dumps(["name", name], separators=(",", ":"))
                for name in ["Affected travelers", "City", "Blocked at first check (%)", "Share of nearby-time opportunity (%)"]
            ],
        })
    if key == "05_weekly":
        settings.update({
            "graph.dimensions": ["Week starting"],
            "graph.metrics": rates,
            "graph.colors": ["#287D73", "#B86935"],
            "graph.y_axis.title_text": "Share of first checks",
        })
    return settings


def provision():
    login()
    databases = api("GET", "database")["data"]
    db = next((d for d in databases if d["name"] == DATABASE), None)
    if not db:
        db = api(
            "POST",
            "database",
            {"name": DATABASE, "engine": "sqlite", "details": {"db": "/case-data/marketplace.sqlite"}},
        )
    collections = api("GET", "collection")
    collection = next((c for c in collections if c["name"] == COLLECTION), None)
    if not collection:
        collection = api(
            "POST",
            "collection",
            {
                "name": COLLECTION,
                "description": "Independent portfolio project using simulated events and inventory.",
            },
        )
    cid = collection["id"]
    items = api("GET", f"collection/{cid}/items")["data"]
    dash = next(
        (
            i
            for i in items
            if i["model"] == "dashboard"
            and i["name"] in (DASH, "Marketplace availability and booking recovery")
        ),
        None,
    )
    if not dash:
        dash = api(
            "POST",
            "dashboard",
            {
                "name": DASH,
                "collection_id": cid,
                "description": "Simulated sessions · Paris and Rome · 19 Jan to 15 Mar 2026. First explicit slot check per traveler. Explore the supplier and diagnostic tabs.",
            },
        )
    did = dash["id"]
    dash = api("GET", f"dashboard/{did}")
    existing_tabs = {t["name"]: t["id"] for t in dash.get("tabs", [])}
    tabs = [{"id": existing_tabs.get(t, -i - 1), "name": t, "position": i} for i, t in enumerate(TABS)]
    city_filter = {
        "id": "city",
        "name": "City",
        "slug": "city",
        "type": "string/=",
        "sectionId": "string",
        "values_source_type": "static-list",
        "values_source_config": {"values": [["Paris"], ["Rome"]]},
    }
    placed = {c["card_id"]: c["id"] for c in dash["dashcards"]}
    layout = []
    for i, (key, title, chart, tab, x, y, w, h, desc) in enumerate(CARDS):
        tag = {
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, key + ".marketplace.example")),
            "name": "city",
            "display-name": "City",
            "type": "text",
        }
        card = {
            "name": title,
            "description": desc,
            "display": chart,
            "collection_id": cid,
            "visualization_settings": visualization(key, chart),
            "dataset_query": {
                "type": "native",
                "database": db["id"],
                "native": {"query": city_sql(key), "template-tags": {"city": tag}},
            },
        }
        previous = next((v for v in items if v["model"] == "card" and v["name"] == title), None)
        obj = api("PUT", f"card/{previous['id']}", card) if previous else api("POST", "card", card)
        card_id = obj["id"]
        layout.append(
            {
                "id": placed.get(card_id, -100 - i),
                "card_id": card_id,
                "dashboard_tab_id": tabs[tab]["id"],
                "row": y,
                "col": x,
                "size_x": w,
                "size_y": h,
                "series": [],
                "visualization_settings": {"card.title": {
                    "12_blocked": "Seat shortage among travelers who checked a time",
                    "13_eligible": "Nearby time available among blocked travelers",
                    "14_recovered": "Booked within 24 hours among blocked travelers",
                    "01_funnel": "First-visit funnel · share of all listing visitors",
                    "04_suppliers": "Supplier share of the supply gap · hover for affected travelers",
                    "08_mix": "Early and late demand by time before departure",
                    "11_pilot": "Calendar test baseline · A is the current calendar, B is the proposed suggestion",
                }.get(key, title)},
                "parameter_mappings": [
                    {
                        "parameter_id": "city",
                        "card_id": card_id,
                        "target": ["variable", ["template-tag", "city"]],
                    }
                ],
            }
        )
    api(
        "PUT",
        f"dashboard/{did}",
        {"name": DASH, "width": "full", "tabs": tabs, "parameters": [city_filter], "dashcards": layout},
    )
    # A read-only preview is available on the loopback-bound demo service.
    public = api("POST", f"dashboard/{did}/public_link", {})
    print(
        f"Private dashboard: {URL}/dashboard/{did}\nLocal read-only preview: {URL}/public/dashboard/{public['uuid']}"
    )
    print(f"Local editor credentials: {LOGIN}")


if __name__ == "__main__":
    provision()
