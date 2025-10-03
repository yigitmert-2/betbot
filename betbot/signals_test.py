from lib.store import read_sql
from lib.signals import toy_signal

if __name__ == "__main__":
    # load recent odds data from SQLite
    df = read_sql("SELECT * FROM odds_raw ORDER BY _ingested_at DESC LIMIT 2000")
    print("odds loaded:", len(df))

    signals = toy_signal(df, edge_threshold=0.05)
    print("signals found:", len(signals))
    print(signals.head())
