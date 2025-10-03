"""Performance reporting helpers."""

from __future__ import annotations

from lib.store import read_sql


def summary() -> None:
    df = read_sql("SELECT change FROM ledger ORDER BY created_at")
    if df.empty:
        print("No ledger records yet.")
        return

    total_pnl = df["change"].sum()
    roi = total_pnl  # stake units are 1, so this equals PnL in units
    print(f"Total PnL (units): {total_pnl:.2f}")
    print(f"ROI (units): {roi:.2f}")


def main() -> None:
    summary()


if __name__ == "__main__":
    main()
