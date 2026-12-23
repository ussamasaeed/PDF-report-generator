"""Generate reports/test.pdf from the current SQLite shop data."""
from pathlib import Path

from report import getAllOrders, getReportData
from renderer import render_report_pdf

PROJECT_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = PROJECT_DIR / "reports" / "test.pdf"


if __name__ == "__main__":
    report_data = getReportData()
    all_orders = getAllOrders()
    pdf_path = render_report_pdf(report_data, all_orders, OUTPUT_PATH)
    print(f"PDF report generated: {pdf_path}")
    print(f"Orders included: {len(all_orders)}")
