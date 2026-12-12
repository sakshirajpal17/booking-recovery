"""Compare every saved Metabase question with SQLite for both cities and all cities."""

import sqlite3
from contextlib import closing

from provision import CARDS, COLLECTION, DASH, ROOT, api, city_sql, login


def verify():
    login()
    collection = next(c for c in api("GET", "collection") if c["name"] == COLLECTION)
    items = api("GET", f"collection/{collection['id']}/items")["data"]
    did = next(i["id"] for i in items if i["model"] == "dashboard" and i["name"] == DASH)
    dashboard = api("GET", f"dashboard/{did}")
    cards = {d["card"]["name"]: d for d in dashboard["dashcards"]}
    assert len(cards) == len(CARDS) and len(dashboard["tabs"]) == 3
    with closing(sqlite3.connect(f"file:{ROOT}/data/marketplace.sqlite?mode=ro", uri=True)) as db:
        for key, name, *_ in CARDS:
            dashcard = cards[name]
            cid = dashcard["card_id"]
            assert dashcard["parameter_mappings"][0]["parameter_id"] == "city"
            for city in [None, "Paris", "Rome"]:
                sql = city_sql(key).replace("[[AND city={{city}}]]", "AND city=:city" if city else "")
                expected = [list(r) for r in db.execute(sql, {"city": city})]
                parameters = (
                    []
                    if city is None
                    else [
                        {
                            "type": "string/=",
                            "id": "city",
                            "target": ["variable", ["template-tag", "city"]],
                            "value": [city],
                        }
                    ]
                )
                response = api(
                    "POST",
                    f"dashboard/{did}/dashcard/{dashcard['id']}/card/{cid}/query",
                    {"parameters": parameters},
                )
                if response.get("status") != "completed":
                    raise RuntimeError(f"{name} ({city}): {response.get('error')}")
                assert response["data"]["rows"] == expected, (
                    name,
                    city,
                    response["data"]["rows"][:2],
                    expected[:2],
                )
    print(f"Verified {len(CARDS) * 3} dashboard query results across {len(dashboard['tabs'])} tabs.")


if __name__ == "__main__":
    verify()
