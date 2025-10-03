"""Data collection helpers for BetBot."""

from __future__ import annotations

import pandas as pd

from lib.clients import OddsClient, FootballData
from lib.transform import flatten_odds
from lib.store import save_df, read_sql

HISTORY_COLUMNS = [
    "utcDate",
    "homeTeam.name",
    "awayTeam.name",
    "score.fullTime.home",
    "score.fullTime.away",
]


def _store_odds() -> None:
    print("fetching odds...", flush=True)
    odds = OddsClient().odds()
    print("events:", len(odds))

    df = flatten_odds(odds)
    print(df.head(3))
    print("rows:", len(df))

    save_df(df, "odds_raw")
    print("saved odds rows:", len(df))

    preview = read_sql("SELECT * FROM odds_raw ORDER BY _ingested_at DESC LIMIT 5")
    print(preview)


def _store_match_history(days: int = 60) -> None:
    print(f"fetching finished matches (last {days} days)...", flush=True)
    payload = FootballData().finished_matches(days=days)
    matches = payload.get("matches", [])
    if not matches:
        print("no finished matches returned; history unchanged")
        return

    raw_df = pd.json_normalize(matches)
    for column in HISTORY_COLUMNS:
        if column not in raw_df.columns:
            raw_df[column] = pd.NA
    df_matches = raw_df[HISTORY_COLUMNS]

    print("finished matches:", len(df_matches))
    save_df(df_matches, "matches_raw", if_exists="replace")
    print("stored match history")


def main() -> None:
    _store_odds()
    _store_match_history(days=60)


if __name__ == "__main__":
    main()
