# lib/models.py
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, Integer, Float, DateTime, Text
from datetime import datetime, timezone

class Base(DeclarativeBase):
    pass

def utcnow():
    return datetime.now(timezone.utc)

class Match(Base):
    __tablename__ = "matches"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), index=True)  # from odds feed (if you map)
    league: Mapped[str | None] = mapped_column(String(32), nullable=True)
    home: Mapped[str | None] = mapped_column(String(128), nullable=True)
    away: Mapped[str | None] = mapped_column(String(128), nullable=True)
    kickoff: Mapped[str | None] = mapped_column(String(64), nullable=True)  # ISO string for simplicity
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class Signal(Base):
    __tablename__ = "signals"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), index=True)
    selection: Mapped[str] = mapped_column(String(16))  # "Home"/"Draw"/"Away"
    model_prob: Mapped[float | None] = mapped_column(Float, nullable=True)   # optional for later
    fair_odds: Mapped[float | None] = mapped_column(Float, nullable=True)    # 1 / model_prob
    best_price: Mapped[float] = mapped_column(Float)
    bookmaker: Mapped[str | None] = mapped_column(String(64), nullable=True)
    edge: Mapped[float] = mapped_column(Float)   # (price - fair)/fair
    stake_fraction: Mapped[float | None] = mapped_column(Float, nullable=True)
    kelly_full: Mapped[float | None] = mapped_column(Float, nullable=True)
    ev_per_unit: Mapped[float | None] = mapped_column(Float, nullable=True)
    made_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

class Bet(Base):
    __tablename__ = "bets"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), index=True)
    selection: Mapped[str] = mapped_column(String(16))
    price: Mapped[float] = mapped_column(Float)
    stake: Mapped[float] = mapped_column(Float)      # paper stake units
    bookmaker: Mapped[str | None] = mapped_column(String(64))
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    status: Mapped[str] = mapped_column(String(16), default="OPEN")  # OPEN/WON/LOST/PUSH/CANCELLED
    signal_id: Mapped[int | None] = mapped_column(Integer, nullable=True)    # reference to Signal.id (not FK-enforced here)

class Ledger(Base):
    __tablename__ = "ledger"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    bet_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change: Mapped[float] = mapped_column(Float)      # +PNL or -stake for placement fee if you model it (we won't)
    reason: Mapped[str] = mapped_column(String(32))   # "STAKE", "SETTLE"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
