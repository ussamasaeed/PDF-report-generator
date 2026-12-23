# Python PDF Report Generator — Stages 0–4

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

- `app.py` — FastAPI health, report creation, metadata, and PDF download endpoints.
- `seed.py` — repeatable 200-order database seeder.
- `check_db.py` — verifies the row count.
- `report.py` — SQL aggregation (`getReportData`) and all-order retrieval (`getAllOrders`).
- `test_report.py` — prints the Stage 2 report object as JSON.
- `renderer.py` — builds the HTML report and renders it with Playwright.
- `generate_pdf.py` — generates `reports/test.pdf`.
- `test_pdf.py` — PDF pagination and header verification.
- `test_api.py` — end-to-end API creation, metadata, 404, and PDF download checks.
- `reports/` — sample PDF plus generated reports referenced by the SQLite `reports` table.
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

## 6. Stage 4 — serve generated reports by link

Start the API on the workshop checkpoint port:

```bash
uvicorn app:app --reload --port 3000
```

The API creates a `reports` table in `report.db` automatically. Each row stores a unique report ID, its relative PDF path, and a UTC `created_at` timestamp.

Create a report. This request intentionally waits while SQLite is queried, Chromium renders the PDF into `reports/<id>.pdf`, and the metadata row is inserted:

```bash
time curl -i -X POST http://localhost:3000/reports
```

The response is HTTP `201 Created` with JSON shaped like:

```json
{"id":"<report-id>","file":"/reports/<report-id>/file"}
```

Use the returned ID to retrieve metadata and download the PDF:

```bash
curl -i http://localhost:3000/reports/<report-id>
curl -o my-report.pdf http://localhost:3000/reports/<report-id>/file
```

`GET /reports/{id}` returns `id`, `path`, `created_at`, and `file`. Unknown IDs return `404`. `GET /reports/{id}/file` uses FastAPI `FileResponse` to serve the PDF from disk; the other endpoints return only JSON metadata.

Run the end-to-end API checkpoint (it generates and downloads a real PDF):

```bash
python test_api.py
```

**When to move this out of the request:** move generation to a background job once report rendering regularly approaches request timeout limits, occupies API workers long enough to affect responsiveness, or concurrent requests begin queuing behind PDF generation.

Stage 4 commit:

```bash
git add app.py test_api.py requirements.txt README.md report.db reports/
git commit -m "Stage 4: generate and serve by link"
```


## 7. Stage 5 — make daily report creation idempotent

A normal `POST /reports` checks for a report created on the current UTC date before doing any rendering. If one exists, the API returns that report's ID and file link with `200 OK`; otherwise it generates and stores one PDF and returns `201 Created`. Send `{"force": true}` to deliberately create another report even when today's report already exists:

```bash
curl -i -X POST http://localhost:3000/reports
curl -i -X POST http://localhost:3000/reports
curl -i -X POST http://localhost:3000/reports -H 'Content-Type: application/json' -d '{"force": true}'
```

The two normal calls should return the same ID, while the forced call returns a new ID. SQLite `BEGIN IMMEDIATE` holds a write lock across the daily check and PDF generation, so simultaneous requests cannot both pass the check and create duplicate files.

This check protects against double-clicks, retries, and concurrent duplicate submissions generating multiple reports and consuming extra CPU, disk, and database writes. A missing check in a real billing workflow can charge a customer twice when a payment request is retried.

Run the idempotency and API checkpoint:

```bash
python test_api.py
```

Stage 5 commit:

```bash
git add app.py test_api.py README.md
git commit -m "Stage 5: duplicate requests make one report"
```
