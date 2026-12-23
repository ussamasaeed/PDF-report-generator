"""SQL aggregation queries for the Stage 2 shop report."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).with_name("report.db")


def getReportData():
    """Return four report sections calculated from the orders database.

    The seven-day series includes dates with zero orders, so consumers always
    receive a complete, chronological seven-day window.
    """
    today = date.today()
    start_date = today - timedelta(days=6)

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row

        totals_row = connection.execute("""
            SELECT COUNT(*) AS total_orders,
                   COALESCE(ROUND(SUM(amount), 2), 0) AS total_revenue
            FROM orders
        """).fetchone()

        top_products_rows = connection.execute("""
            SELECT product,
                   COUNT(*) AS order_count,
                   ROUND(SUM(amount), 2) AS revenue
            FROM orders
            GROUP BY product
            ORDER BY revenue DESC, product ASC
            LIMIT 5
        """).fetchall()

        daily_rows = connection.execute("""
            SELECT created_at AS day, COUNT(*) AS order_count
            FROM orders
            WHERE created_at >= ? AND created_at <= ?
            GROUP BY created_at
            ORDER BY created_at ASC
        """, (start_date.isoformat(), today.isoformat())).fetchall()

    daily_counts = {row["day"]: row["order_count"] for row in daily_rows}
    orders_per_day = [
        {"date": (start_date + timedelta(days=offset)).isoformat(),
         "orders": daily_counts.get((start_date + timedelta(days=offset)).isoformat(), 0)}
        for offset in range(7)
    ]

    return {
        "summary": {
            "total_orders": totals_row["total_orders"],
            "total_revenue": totals_row["total_revenue"],
        },
        "top_products_by_revenue": [dict(row) for row in top_products_rows],
        "orders_per_day_last_7_days": orders_per_day,
        "report_period": {
            "start_date": start_date.isoformat(),
            "end_date": today.isoformat(),
        },
    }


def getAllOrders():
    """Return every order for the detailed table in the PDF report."""
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("""
            SELECT id, customer, product, amount, created_at
            FROM orders
            ORDER BY created_at DESC, id DESC
        """).fetchall()
    return [dict(row) for row in rows]
