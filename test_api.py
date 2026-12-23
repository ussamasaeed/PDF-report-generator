"""End-to-end API checkpoint for daily idempotency and PDF download."""
from io import BytesIO
from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

from fastapi.testclient import TestClient
from pypdf import PdfReader

import app as api


def test_report_api():
    # Isolate bookkeeping so the checkpoint is repeatable even if the sample
    # database already contains reports created earlier today.
    original_db_path = api.DB_PATH
    original_files = set(api.REPORTS_DIR.glob("*.pdf"))
    with tempfile.TemporaryDirectory(prefix="report-api-test-") as temp_dir:
        isolated_db = Path(temp_dir) / "report.db"
        shutil.copy2(original_db_path, isolated_db)
        api.DB_PATH = isolated_db
        with sqlite3.connect(isolated_db) as connection:
            connection.execute("DELETE FROM reports")

        generated_files = set()
        try:
            with TestClient(api.app) as client:
                started = time.perf_counter()
                first = client.post("/reports")
                elapsed = time.perf_counter() - started
                assert first.status_code == 201, first.text
                first_body = first.json()
                assert first_body["file"] == f"/reports/{first_body['id']}/file"

                second = client.post("/reports")
                assert second.status_code == 200, second.text
                second_body = second.json()
                assert second_body["id"] == first_body["id"]
                assert second_body["file"] == first_body["file"]

                generated_files = set(api.REPORTS_DIR.glob("*.pdf")) - original_files
                assert len(generated_files) == 1, generated_files

                forced = client.post("/reports", json={"force": True})
                assert forced.status_code == 201, forced.text
                forced_body = forced.json()
                assert forced_body["id"] != first_body["id"]
                assert forced_body["file"] != first_body["file"]
                generated_files = set(api.REPORTS_DIR.glob("*.pdf")) - original_files
                assert len(generated_files) == 2, generated_files

                details = client.get(f"/reports/{first_body['id']}")
                assert details.status_code == 200
                body = details.json()
                assert body["id"] == first_body["id"]
                assert body["path"] == f"reports/{first_body['id']}.pdf"
                assert body["file"] == first_body["file"]
                assert body["created_at"]

                missing = client.get("/reports/not-a-real-report-id")
                assert missing.status_code == 404
                missing_file = client.get("/reports/not-a-real-report-id/file")
                assert missing_file.status_code == 404

                download = client.get(first_body["file"])
                assert download.status_code == 200
                assert download.headers["content-type"].startswith("application/pdf")
                assert download.content.startswith(b"%PDF-")
                pdf = PdfReader(BytesIO(download.content))
                assert len(pdf.pages) >= 2
                assert "ID" in (pdf.pages[0].extract_text() or "")
        finally:
            api.DB_PATH = original_db_path
            for file_path in set(api.REPORTS_DIR.glob("*.pdf")) - original_files:
                file_path.unlink(missing_ok=True)

    print(f"PASS first POST completed in {elapsed:.2f}s and returned 201")
    print("PASS immediate second POST returned 200 with the same report ID")
    print("PASS the two requests created exactly one new PDF file")
    print("PASS force=true bypassed the daily check and created a new report")
    print("PASS metadata, 404 handling, and valid PDF download")


if __name__ == "__main__":
    test_report_api()
