"""FastAPI endpoints for generating, listing, and downloading PDF reports."""
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import uuid

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from report import DB_PATH, getAllOrders, getReportData
from renderer import render_report_pdf

app = FastAPI(title="PDF Report Generator API", version="0.5.0")
PROJECT_DIR = Path(__file__).resolve().parent
REPORTS_DIR = PROJECT_DIR / "reports"


def init_reports_table() -> None:
    """Create report bookkeeping alongside the orders table, if needed."""
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id TEXT PRIMARY KEY,
                path TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        connection.commit()


@app.on_event("startup")
def startup() -> None:
    init_reports_table()


@app.get("/health")
def health():
    return {"status": "ok"}


class ReportRequest(BaseModel):
    force: bool = False


@app.post("/reports")
def create_report(payload: ReportRequest | None = None, response: Response = None):
    """Generate at most one report per UTC day unless force=true is supplied.

    BEGIN IMMEDIATE serializes competing POST requests across processes: the
    second request waits for the first to commit, then reuses its report row.
    """
    init_reports_table()
    force = payload.force if payload is not None else False
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    # Keep the write transaction open through rendering so simultaneous
    # requests cannot both pass the daily check and create separate PDFs.
    with sqlite3.connect(DB_PATH, timeout=60) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("BEGIN IMMEDIATE")
        if not force:
            existing = connection.execute(
                "SELECT id FROM reports WHERE date(created_at) = ? ORDER BY created_at DESC LIMIT 1",
                (today,),
            ).fetchone()
            if existing is not None:
                connection.commit()
                if response is not None:
                    response.status_code = status.HTTP_200_OK
                return {"id": existing["id"], "file": f"/reports/{existing['id']}/file"}

        report_id = uuid.uuid4().hex
        relative_path = f"reports/{report_id}.pdf"
        absolute_path = PROJECT_DIR / relative_path
        try:
            report_data = getReportData()
            all_orders = getAllOrders()
            render_report_pdf(report_data, all_orders, absolute_path)
            created_at = now.isoformat(timespec="seconds")
            connection.execute(
                "INSERT INTO reports (id, path, created_at) VALUES (?, ?, ?)",
                (report_id, relative_path, created_at),
            )
            connection.commit()
        except Exception:
            connection.rollback()
            absolute_path.unlink(missing_ok=True)
            raise

    if response is not None:
        response.status_code = status.HTTP_201_CREATED
    return {"id": report_id, "file": f"/reports/{report_id}/file"}


@app.get("/reports/{report_id}")
def get_report(report_id: str):
    init_reports_table()
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT id, path, created_at FROM reports WHERE id = ?", (report_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": row["id"],
        "path": row["path"],
        "created_at": row["created_at"],
        "file": f"/reports/{row['id']}/file",
    }


@app.get("/reports/{report_id}/file")
def download_report(report_id: str):
    init_reports_table()
    with sqlite3.connect(DB_PATH) as connection:
        row = connection.execute(
            "SELECT path FROM reports WHERE id = ?", (report_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")
    pdf_path = (PROJECT_DIR / row[0]).resolve()
    if not pdf_path.is_relative_to(REPORTS_DIR.resolve()) or not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"{report_id}.pdf",
    )
