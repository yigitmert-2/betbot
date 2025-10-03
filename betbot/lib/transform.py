import pandas as pd
from datetime import datetime, timezone

def flatten_odds(payload):
    rows = []
    for event in payload:
        for bk in event.get("bookmakers", []):
            for mkt in bk.get("markets", []):
                for out in mkt.get("outcomes", []):
                    rows.append({
                        "event_id": event.get("id"),
                        "sport_key": event.get("sport_key"),
                        "commence_time": event.get("commence_time"),
                        "home": event.get("home_team"),
                        "away": event.get("away_team"),
                        "bookmaker": bk.get("key"),
                        "market": mkt.get("key"),
                        "name": out.get("name"),
                        "price": out.get("price"),
                        "point": out.get("point"),
                        "_ingested_at": datetime.now(timezone.utc).isoformat()
                    })
    return pd.DataFrame(rows)
