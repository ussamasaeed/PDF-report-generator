"""Print the seeded order count as a Stage 1 checkpoint."""
import sqlite3
from pathlib import Path

db_path = Path(__file__).with_name("report.db")
with sqlite3.connect(db_path) as connection:
    count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
print(f"SELECT COUNT(*) FROM orders -> {count}")
