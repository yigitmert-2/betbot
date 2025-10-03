"""Settle paper bets using match results from matches_raw."""

from __future__ import annotations

from typing import Dict, Tuple

import pandas as pd
from sqlalchemy import select

from lib.db import SessionLocal
from lib.models import Bet, Ledger
from lib.model_poisson import _norm_name as normalize_team
from lib.store import read_sql

VALID_OUTCOMES: set[str] = {"WON", "LOST", "PUSH"}

ResultKey = Tuple[str, str]
ResultValue = Tuple[int, int]


def _load_results() -> Dict[ResultKey, ResultValue]:
    """Load finished match scores keyed by normalized team names."""
    try:
        df = read_sql(
            'SELECT "homeTeam.name", "awayTeam.name", "score.fullTime.home", "score.fullTime.away" FROM matches_raw'
        )
    except Exception:
        return {}

    if df.empty:
        return {}

    df = df.rename(
        columns={
            "homeTeam.name": "home_name",
            "awayTeam.name": "away_name",
            "score.fullTime.home": "home_goals",
            "score.fullTime.away": "away_goals",
        }
    )

    df["home_goals"] = pd.to_numeric(df["home_goals"], errors="coerce")
    df["away_goals"] = pd.to_numeric(df["away_goals"], errors="coerce")
    df = df.dropna(subset=["home_name", "away_name", "home_goals", "away_goals"])

    df["home_key"] = df["home_name"].map(normalize_team)
    df["away_key"] = df["away_name"].map(normalize_team)

    results: Dict[ResultKey, ResultValue] = {}
    for row in df.itertuples(index=False):
        key = (row.home_key, row.away_key)
        results[key] = (int(row.home_goals), int(row.away_goals))
    return results


def _final_result(home_goals: int, away_goals: int) -> str:
    if home_goals > away_goals:
        return "Home"
    if home_goals < away_goals:
        return "Away"
    return "Draw"


def _decide_outcome_for(bet: Bet, results: Dict[ResultKey, ResultValue]) -> str:
    label = bet.event_id or ""
    if " vs " not in label:
        return "PUSH"

    home_label, away_label = label.split(" vs ", 1)
    key = (normalize_team(home_label), normalize_team(away_label))
    score = results.get(key)
    if not score:
        return "PUSH"

    final = _final_result(*score)
    if bet.selection not in {"Home", "Away", "Draw"}:
        return "PUSH"
    if bet.selection == final:
        return "WON"
    return "LOST"


def settle_open_bets() -> int:
    results = _load_results()

    with SessionLocal() as session:
        open_bets = session.execute(select(Bet).where(Bet.status == "OPEN")).scalars().all()
        if not open_bets:
            return 0

        settled = 0
        for bet in open_bets:
            outcome = _decide_outcome_for(bet, results)
            if outcome not in VALID_OUTCOMES:
                raise ValueError(f"Unsupported outcome '{outcome}' for bet {bet.id}")

            if outcome == "WON":
                pnl = bet.stake * (bet.price - 1.0)
            elif outcome == "PUSH":
                pnl = 0.0
            else:
                pnl = -bet.stake

            bet.status = outcome
            session.add(Ledger(bet_id=bet.id, change=pnl, reason="SETTLE"))
            settled += 1

        session.commit()
        return settled


def main() -> None:
    settled = settle_open_bets()
    if settled:
        print(f"settled {settled} bets")
    else:
        print("no open bets to settle")


if __name__ == "__main__":
    main()
