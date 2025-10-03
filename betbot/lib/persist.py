# lib/persist.py
from typing import Iterable
from sqlalchemy import delete
from sqlalchemy.orm import Session
from lib.models import Signal


def save_signals(session: Session, rows: Iterable[dict]) -> int:
    """Persist the latest set of signals, replacing any earlier run."""
    buffer = [Signal(**row) for row in rows]
    if not buffer:
        session.execute(delete(Signal))  # keep table empty if no signals this run
        session.commit()
        return 0

    session.execute(delete(Signal))
    session.add_all(buffer)
    session.commit()
    return len(buffer)
