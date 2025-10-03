import os
import pandas as pd
from sqlalchemy import create_engine
os.makedirs("data", exist_ok=True)

# SQLite today; swappable later:
engine = create_engine("sqlite:///data/betbot.sqlite", future=True)


def save_df(df, table, if_exists="append"):
    if df is not None and not df.empty:
        df.to_sql(table, engine, if_exists=if_exists, index=False)


def read_sql(sql):
    with engine.connect() as conn:
        return pd.read_sql(sql, conn)
