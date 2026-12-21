"""Create and seed the SQLite orders database.

Safe to run repeatedly: the orders table is cleared before inserting
a fresh batch of 200 development records.
"""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("report.db")
PRODUCTS = [
    "Notebook", "Desk Lamp", "Water Bottle",
    "Backpack", "Wireless Mouse", "Coffee Mug",
]
CUSTOMERS = [
    "Avery", "Jordan", "Taylor", "Morgan", "Casey",
    "Riley", "Jamie", "Alex", "Cameron", "Drew",
]


def seed():
    rng = random.Random()  # Fresh random development data on each run.
    today = date.today()
    rows = []
    for _ in range(200):
        created = today - timedelta(days=rng.randint(0, 29))
        rows.append((
            rng.choice(CUSTOMERS),
            rng.choice(PRODUCTS),
            round(rng.uniform(5, 200), 2),
            created.isoformat(),
        ))

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer TEXT NOT NULL,
                product TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount >= 0),
                created_at TEXT NOT NULL
            )
        """)
        connection.execute("DELETE FROM orders")
        connection.executemany("""
            INSERT INTO orders (customer, product, amount, created_at)
            VALUES (?, ?, ?, ?)
        """, rows)
        count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    print(f"Seed complete: {count} orders in {DB_PATH.name}")


if __name__ == "__main__":
    seed()
