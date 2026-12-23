"""End-to-end API checkpoint for report creation and PDF download."""
from fastapi.testclient import TestClient
from pypdf import PdfReader
from io import BytesIO

from app import app


def test_report_api():
    with TestClient(app) as client:
        response = client.post("/reports")
        assert response.status_code == 201, response.text
        created = response.json()
        assert created["id"]
        assert created["file"] == f"/reports/{created['id']}/file"

        details = client.get(f"/reports/{created['id']}")
        assert details.status_code == 200
        body = details.json()
        assert body["id"] == created["id"]
        assert body["path"] == f"reports/{created['id']}.pdf"
        assert body["file"] == created["file"]
        assert body["created_at"]

        missing = client.get("/reports/not-a-real-report-id")
        assert missing.status_code == 404
        missing_file = client.get("/reports/not-a-real-report-id/file")
        assert missing_file.status_code == 404

        download = client.get(created["file"])
        assert download.status_code == 200
        assert download.headers["content-type"].startswith("application/pdf")
        assert download.content.startswith(b"%PDF-")
        pdf = PdfReader(BytesIO(download.content))
        assert len(pdf.pages) >= 2
        assert "ID" in (pdf.pages[0].extract_text() or "")

    print("PASS POST /reports returns 201 with a file link")
    print("PASS GET /reports/{id} returns stored report metadata")
    print("PASS unknown report IDs return 404")
    print("PASS GET /reports/{id}/file downloads a valid multi-page PDF")


if __name__ == "__main__":
    test_report_api()
