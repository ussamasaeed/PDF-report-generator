# Python PDF Report Generator — Stages 0 and 1

This project implements the **Python lane** for the first two workshop stages.
It uses FastAPI, Python's built-in `sqlite3`, and Playwright.

## Requirements

- Python 3.10+
- Git
- Internet access for installing Python packages and Chromium

## 1. Create an environment and install dependencies

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
.venv\\Scripts\\Activate.ps1
```

Install the packages and Playwright's Chromium browser:

```bash
python -m pip install -r requirements.txt
playwright install chromium
```

If your Linux machine reports missing operating-system browser libraries, run:

```bash
playwright install --with-deps chromium
```

## 2. Start the API (Stage 0)

```bash
uvicorn app:app --reload --port 8000
```

In another terminal, check the endpoint:

```bash
curl -i http://localhost:8000/health
```

Expected response: HTTP `200 OK` and JSON:

```json
{"status":"ok"}
```

You can also open the interactive API docs at http://localhost:8000/docs.

## 3. Seed the database (Stage 1)

In the project directory, run:

```bash
python seed.py
python check_db.py
```

Expected output includes:

```text
Seed complete: 200 orders in report.db
SELECT COUNT(*) FROM orders -> 200
```

Run `python seed.py` a second time, then `python check_db.py` again.
The count remains exactly **200** because the script deletes existing rows
before inserting a fresh batch. This makes the seed operation repeatable.

## Database schema

`report.db` contains one table:

| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER | Primary key, auto-increment |
| `customer` | TEXT | Customer name |
| `product` | TEXT | Product name |
| `amount` | REAL | Order amount |
| `created_at` | TEXT | ISO date (`YYYY-MM-DD`) |

The seed script generates 200 orders across six products, with amounts from
5 to 200 and dates within the last 30 days.

## Files

- `app.py` — FastAPI application with `GET /health`
- `seed.py` — creates the table and replaces its contents with 200 rows
- `check_db.py` — verifies the row count
- `report.db` — pre-seeded SQLite database
- `requirements.txt` — Python dependencies

## Git commits

After verifying Stage 0:

```bash
git init
git add app.py requirements.txt README.md .gitignore
git commit -m "Stage 0: setup ready"
```

After verifying Stage 1:

```bash
git add seed.py check_db.py report.db
git commit -m "Stage 1: seeded report.db"
```

Then create an empty GitHub repository and follow GitHub's instructions to
add it as `origin` and push your branch. Do not commit your virtual
environment or local secrets.


## 4. SQL aggregation report (Stage 2)

Run the report test script:

```bash
python test_report.py
```

It prints one valid JSON object with four sections:

- `summary` — total order count and total revenue (`COUNT`, `SUM`).
- `top_products_by_revenue` — up to five products, grouped and sorted by revenue.
- `orders_per_day_last_7_days` — daily order counts for the latest seven calendar days, including zero-count days.
- `report_period` — the inclusive start and end dates for that seven-day window.

The implementation lives in `report.py`; call `getReportData()` to receive the
Python dictionary. SQL performs the totals and grouping, and Python fills any
missing dates with zero so the daily series always contains seven entries.

After checking the JSON output, commit Stage 2:

```bash
git add report.py test_report.py README.md
git commit -m "Stage 2: aggregation queries"
```
