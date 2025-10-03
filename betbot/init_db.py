# init_db.py
from lib.db import engine
from lib.models import Base

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    print("OK: tables created.")
