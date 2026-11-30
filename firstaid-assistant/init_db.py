"""Run `python init_db.py` to (re)create the database with the sample knowledge base."""
import os
import sys

from database import init_db

path = os.getenv("DATABASE_PATH", os.path.join("data", "firstaid.db"))
init_db(path, reset="--reset" in sys.argv)
print(f"Database ready at {path}")
