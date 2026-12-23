"""Generate the Stage 3 PDF and verify its basic pagination."""
from pathlib import Path

from pypdf import PdfReader

from report import getAllOrders, getReportData
from renderer import build_report_html, render_report_pdf

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = PROJECT_DIR / "reports" / "test.pdf"


def main():
    data = getReportData()
    orders = getAllOrders()
    html = build_report_html(data, orders)

    # Guard the two important print-layout requirements against regressions.
    assert "tr { break-inside: avoid; page-break-inside: avoid; }" in html
    assert "<thead>" in html and "<tbody>" in html
    assert len(orders) > 0, "The seeded database should contain order rows."

    render_report_pdf(data, orders, OUTPUT_PATH)
    reader = PdfReader(str(OUTPUT_PATH))
    page_count = len(reader.pages)
    assert page_count >= 2, f"Expected at least 2 PDF pages, got {page_count}."
    expected_header = "ID Customer Product Amount Order date"
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        assert expected_header in page_text, (
            f"The all-orders table header is missing from PDF page {page_number}."
        )

    # Confirm the long detail table header repeats on every page.
    print(f"PASS: generated {OUTPUT_PATH.relative_to(PROJECT_DIR)}")
    print(f"PASS: {len(orders)} orders rendered across {page_count} PDF pages")
    print("PASS: all-orders table header repeats on every page")
    print("PASS: print CSS prevents row splitting and table headers use thead")


if __name__ == "__main__":
    main()
