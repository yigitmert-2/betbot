"""Generate and persist betting signals."""

from __future__ import annotations

import pandas as pd
from sqlalchemy.exc import OperationalError

from lib.store import read_sql
from lib.signals import model_signal, to_signal_rows
from lib.db import SessionLocal
from lib.persist import save_signals

EMPTY_HISTORY_COLUMNS = [
    "utcDate",
    "homeTeam.name",
    "awayTeam.name",
    "score.fullTime.home",
    "score.fullTime.away",
]


def _load_matches_history() -> pd.DataFrame:
    try:
        return read_sql("SELECT * FROM matches_raw")
    except OperationalError as exc:
        if "no such table" in str(exc).lower():
            print("matches_raw table missing; continuing with default model priors.")
            return pd.DataFrame(columns=EMPTY_HISTORY_COLUMNS)
        raise


def main(
    limit: int = 8000,
    edge_threshold: float = 0.03,
    kelly_fraction: float = 0.25,
    min_kelly: float = 0.005,
    max_kelly: float = 0.02,
) -> None:
    """Run the Poisson model signal pipeline and persist any qualifying edges."""
    df_odds = read_sql(f"SELECT * FROM odds_raw ORDER BY _ingested_at DESC LIMIT {limit}")
    df_hist = _load_matches_history()

    print("odds rows:", len(df_odds), "| matches rows:", len(df_hist))
    sig_df = model_signal(
        df_odds,
        df_hist,
        edge_threshold=edge_threshold,
        kelly_fraction=kelly_fraction,
        min_kelly=min_kelly,
        max_kelly=max_kelly,
    )
    print("signals:", len(sig_df))

    if sig_df.empty:
        # ensure previous signals are cleared if we have nothing this run
        rows = []
    else:
        total_stake = sig_df["stake_fraction"].sum()
        print(f"total stake fraction: {total_stake:.3f}")
        rows = to_signal_rows(sig_df)

    with SessionLocal() as session:
        inserted = save_signals(session, rows)
    print(f"saved {inserted} signals to DB")


if __name__ == "__main__":
    main()
