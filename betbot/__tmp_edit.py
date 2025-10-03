from pathlib import Path
path = Path('lib/models.py')
text = path.read_text()
old = "    best_price: Mapped[float] = mapped_column(Float)\n    bookmaker: Mapped[str | None] = mapped_column(String(64), nullable=True)\n    edge: Mapped[float] = mapped_column(Float)   # (price - fair)/fair\n"
new = "    best_price: Mapped[float] = mapped_column(Float)\n    bookmaker: Mapped[str | None] = mapped_column(String(64), nullable=True)\n    edge: Mapped[float] = mapped_column(Float)   # (price - fair)/fair\n    stake_fraction: Mapped[float | None] = mapped_column(Float, nullable=True)\n    kelly_full: Mapped[float | None] = mapped_column(Float, nullable=True)\n    ev_per_unit: Mapped[float | None] = mapped_column(Float, nullable=True)\n"
if old not in text:
    raise SystemExit('pattern not found')
path.write_text(text.replace(old, new))
