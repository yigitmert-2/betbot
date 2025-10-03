import os
import time
from datetime import date, timedelta
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()


class OddsClient:
    BASE = "https://api.the-odds-api.com/v4"

    def __init__(self, key=None):
        self.key = key or os.environ["ODDS_API_KEY"]

    def odds(self, sport="soccer_epl", regions="eu", markets="h2h,totals"):
        response = requests.get(
            f"{self.BASE}/sports/{sport}/odds/",
            params={"regions": regions, "markets": markets, "oddsFormat": "decimal", "apiKey": self.key},
            timeout=30,
        )
        response.raise_for_status()
        time.sleep(0.5)  # be nice to free tiers
        return response.json()


class FootballData:
    BASE = "https://api.football-data.org/v4"

    def __init__(self, token=None):
        self.token = token or os.environ["FOOTBALL_DATA_KEY"]

    def _request(self, path: str, retries: int = 3, backoff: float = 1.0, **params: Any):
        attempt = 0
        while True:
            attempt += 1
            response = requests.get(
                f"{self.BASE}{path}",
                headers={"X-Auth-Token": self.token},
                params=params or None,
                timeout=30,
            )
            if response.status_code == 429 and attempt <= retries:
                sleep_for = backoff * attempt
                time.sleep(sleep_for)
                continue
            response.raise_for_status()
            return response.json()

    def todays_matches(self):
        return self._request("/matches")

    def finished_matches(self, competition="PL", days: int = 120, chunk: int = 10):
        """Fetch finished matches for the past `days` days, chunked to satisfy API limits."""
        end = date.today()
        start = end - timedelta(days=days)
        matches: list[dict] = []
        current = start
        while current <= end:
            window_end = min(current + timedelta(days=chunk - 1), end)
            payload = self._request(
                "/matches",
                competitions=competition,
                dateFrom=current.isoformat(),
                dateTo=window_end.isoformat(),
                status="FINISHED",
            )
            matches.extend(payload.get("matches", []))
            current = window_end + timedelta(days=1)
            time.sleep(0.3)
        return {"matches": matches}
