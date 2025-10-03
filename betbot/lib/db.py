# lib/db.py
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DB_URL = os.environ.get("DB_URL", "sqlite:///data/betbot.sqlite")

# Echo=False keeps logs quiet. Set True if you want to see generated SQL.
engine = create_engine(DB_URL, future=True, echo=False)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
