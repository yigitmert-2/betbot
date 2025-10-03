"""Utility helpers to inspect the local SQLite database."""

from __future__ import annotations

import argparse
import re
from typing import Iterable, Sequence

from sqlalchemy import text
from sqlalchemy.engine import Connection

from lib.db import engine

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _stringify(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, float):
        # Trim trailing zeros for readability.
        text_value = ("%.8f" % value).rstrip("0").rstrip(".")
        return text_value or "0"
    return str(value)


def _print_table(columns: Sequence[str], rows: Sequence[Sequence[object]]) -> None:
    if not columns:
        print("(no columns returned)")
        return

    widths = [len(col) for col in columns]
    string_rows = [[_stringify(col) for col in row] for row in rows]
    for row in string_rows:
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))

    header = " | ".join(col.ljust(widths[idx]) for idx, col in enumerate(columns))
    rule = "-+-".join("-" * width for width in widths)
    print(header)
    print(rule)

    if not string_rows:
        print("(no rows)")
        return

    for row in string_rows:
        print(" | ".join(value.ljust(widths[idx]) for idx, value in enumerate(row)))


def _list_tables(conn: Connection) -> Iterable[str]:
    result = conn.execute(
        text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    )
    return [row[0] for row in result]


def _get_schema(conn: Connection, table: str) -> str | None:
    stmt = text("SELECT sql FROM sqlite_master WHERE type='table' AND name=:name")
    return conn.execute(stmt, {"name": table}).scalar()


def _validate_identifier(name: str) -> str:
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(f"Invalid table name: {name!r}")
    return name


def dump_table(conn: Connection, table: str, limit: int) -> None:
    table = _validate_identifier(table)
    stmt = text(f"SELECT * FROM {table} LIMIT :limit")
    result = conn.execute(stmt, {"limit": limit})
    columns = result.keys()
    rows = [tuple(row) for row in result.fetchall()]
    _print_table(columns, rows)


def run_sql(conn: Connection, sql: str) -> None:
    sql_lower = sql.lstrip().lower()
    if not sql_lower.startswith("select"):
        raise ValueError("Only SELECT statements are permitted for safety.")
    result = conn.execute(text(sql))
    columns = result.keys()
    rows = [tuple(row) for row in result.fetchall()]
    _print_table(columns, rows)


def show_paper_trades(conn: Connection, limit: int, status: str | None) -> None:
    sql = (
        "SELECT id, event_id, selection, price, stake, bookmaker, status, placed_at "
        "FROM bets "
    )
    params: dict[str, object] = {"limit": limit}
    if status:
        sql += "WHERE status = :status "
        params["status"] = status
    sql += "ORDER BY placed_at DESC LIMIT :limit"
    result = conn.execute(text(sql), params)
    columns = result.keys()
    rows = [tuple(row) for row in result.fetchall()]
    _print_table(columns, rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect the SQLite database without sqlite3.exe")
    parser.add_argument("table", nargs="?", help="Table to dump. Omit to list tables only.")
    parser.add_argument("--limit", type=int, default=20, help="Row limit when dumping a table")
    parser.add_argument("--sql", type=str, help="Run a custom SELECT statement")
    parser.add_argument("--schema", action="store_true", help="Show CREATE TABLE statement before rows")
    parser.add_argument(
        "--paper",
        action="store_true",
        help="Show recent paper trades from the bets table",
    )
    parser.add_argument(
        "--paper-status",
        choices=["OPEN", "WON", "LOST", "PUSH", "CANCELLED"],
        help="Optional status filter when showing paper trades",
    )
    args = parser.parse_args()

    with engine.connect() as conn:
        if args.sql:
            try:
                run_sql(conn, args.sql)
            except Exception as exc:
                print(f"Query failed: {exc}")
            return

        if args.paper:
            show_paper_trades(conn, args.limit, args.paper_status)
            return

        if not args.table:
            print("Available tables:")
            tables = _list_tables(conn)
            if not tables:
                print("  (no tables found)")
            else:
                for name in tables:
                    print(f"  {name}")
            return

        table = args.table
        if args.schema:
            schema = _get_schema(conn, table)
            if schema:
                print(schema)
            else:
                print(f"No schema information found for table '{table}'.")
        try:
            dump_table(conn, table, args.limit)
        except ValueError as exc:
            print(f"Error: {exc}")
        except Exception as exc:
            print(f"Query failed: {exc}")


if __name__ == "__main__":
    main()
