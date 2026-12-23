# Python PDF Report Generator — Stages 0–3

This project implements the Python lane of the workshop using **FastAPI**, Python's built-in **sqlite3**, and **Playwright** with headless Chromium.

## Requirements

- Python 3.10+
- Git
- Internet access to install Python packages and Playwright Chromium

## 1. Install and set up

```bash
python -m venv .venv
```

Activate the environment:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies and Chromium:

```bash
python -m pip install -r requirements.txt
playwright install chromium
```

On Linux, if browser system libraries are missing, use:

```bash
playwright install --with-deps chromium
```

## 2. Stage 0 — API health endpoint

Start the FastAPI server:

```bash
uvicorn app:app --reload --port 8000
```

Check it in another terminal:

```bash
curl -i http://localhost:8000/health
```

Expected response: HTTP `200 OK` and `{"status":"ok"}`. Interactive API docs are at http://localhost:8000/docs.

## 3. Stage 1 — seed the SQLite database

```bash
python seed.py
python check_db.py
```

The seed script creates `report.db` and replaces the `orders` table contents with 200 generated orders. Run it twice: the count remains 200 because existing rows are deleted before the new batch is inserted.

The `orders` table contains `id`, `customer`, `product`, `amount`, and `created_at`.

## 4. Stage 2 — SQL aggregation report

```bash
python test_report.py
```

The script prints a JSON object returned by `getReportData()` in `report.py`, containing:

- `summary`: total orders and total revenue (`COUNT`, `SUM`).
- `top_products_by_revenue`: up to five products, grouped and sorted by revenue.
- `orders_per_day_last_7_days`: daily order counts for the last seven calendar days, including zero-count days.
- `report_period`: the inclusive dates for that seven-day window.

`getAllOrders()` returns every order for the detailed PDF table.

## 5. Stage 3 — render HTML to PDF

Generate the report:

```bash
python generate_pdf.py
```

The PDF is written to `reports/test.pdf`. The HTML template and Playwright renderer are in `renderer.py`. It includes today's report date, total orders, total revenue, the top-five product table, the last-seven-days table, and all order records.

Print layout safeguards are included:

- `tr { break-inside: avoid; page-break-inside: avoid; }` keeps a table row together across page breaks.
- Table column headings are inside `<thead>`, allowing Chromium to repeat them on subsequent pages.
- The PDF uses A4 paper with print backgrounds enabled.

Run the Stage 3 verification:

```bash
python test_pdf.py
```

The test creates `reports/test.pdf`, checks that it has at least two pages, verifies that the all-orders table header is present on every page, and checks the print CSS requirements. The generated sample PDF is included in this project ZIP.

## Project files

- `app.py` — FastAPI application and `GET /health`.
- `seed.py` — repeatable 200-order database seeder.
- `check_db.py` — verifies the row count.
- `report.py` — SQL aggregation (`getReportData`) and all-order retrieval (`getAllOrders`).
- `test_report.py` — prints the Stage 2 report object as JSON.
- `renderer.py` — builds the HTML report and renders it with Playwright.
- `generate_pdf.py` — generates `reports/test.pdf`.
- `test_pdf.py` — PDF pagination and header verification.
- `report.db` — seeded SQLite database.
- `reports/test.pdf` — generated sample report.
- `requirements.txt` — Python dependencies.

## Git commits

Use the workshop commit names after completing each checkpoint:

```bash
git init
git add app.py requirements.txt README.md .gitignore
git commit -m "Stage 0: setup ready"

git add seed.py check_db.py report.db
git commit -m "Stage 1: seeded report.db"

git add report.py test_report.py README.md
git commit -m "Stage 2: aggregation queries"

git add renderer.py generate_pdf.py test_pdf.py reports/test.pdf README.md report.py requirements.txt
git commit -m "Stage 3: HTML to PDF with clean page breaks"
```

Create an empty GitHub repository, add it as `origin`, and push your branch using GitHub's instructions. Do not commit your virtual environment or local secrets.
