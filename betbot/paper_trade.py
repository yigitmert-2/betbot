"""Paper-trading implementation with automatic cleanup and staking."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional

from sqlalchemy import delete, desc, select

from lib.db import SessionLocal
from lib.models import Bet, Ledger, Signal

BANKROLL_UNITS = 1000.0
MAX_BETS = 250  # safety cap per run
NEW_SIGNAL_WINDOW_MIN = 30  # only bet on signals made in the last 30 minutes


def _purge_existing_trades(session) -> None:
    session.execute(delete(Ledger))
    session.execute(delete(Bet))


def place_paper_bets(
    *,
    bankroll_units: float = BANKROLL_UNITS,
    max_bets: int = MAX_BETS,
    purge_existing: bool = True,
    signal_window_minutes: Optional[int] = NEW_SIGNAL_WINDOW_MIN,
) -> int:
    """Place paper trades from the latest signals."""
    now = datetime.now(timezone.utc)
    cutoff = None
    if signal_window_minutes is not None:
        cutoff = now - timedelta(minutes=signal_window_minutes)

    with SessionLocal() as session:
        if purge_existing:
            _purge_existing_trades(session)

        query = select(Signal).order_by(desc(Signal.edge)).limit(max_bets)
        if cutoff is not None:
            query = query.where(Signal.made_at >= cutoff)

        signals = list(session.execute(query).scalars())

        placed = 0
        for sig in signals:
            if sig.stake_fraction is None or sig.stake_fraction <= 0:
                continue

            stake_units = bankroll_units * sig.stake_fraction

            bet = Bet(
                event_id=sig.event_id,
                selection=sig.selection,
                price=sig.best_price,
                stake=stake_units,
                bookmaker=sig.bookmaker,
                signal_id=sig.id,
                status="OPEN",
            )
            session.add(bet)
            placed += 1

        session.commit()
        return placed


def main(
    *,
    bankroll_units: float = BANKROLL_UNITS,
    max_bets: int = MAX_BETS,
    purge_existing: bool = True,
    signal_window_minutes: Optional[int] = NEW_SIGNAL_WINDOW_MIN,
) -> None:
    placed = place_paper_bets(
        bankroll_units=bankroll_units,
        max_bets=max_bets,
        purge_existing=purge_existing,
        signal_window_minutes=signal_window_minutes,
    )
    if placed:
        print(f"paper bets placed: {placed}")
    else:
        print("no new paper bets to place")


if __name__ == "__main__":
    main()
