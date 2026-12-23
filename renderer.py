"""HTML template and Playwright PDF rendering for the shop report."""
from datetime import date
from html import escape
from pathlib import Path
import shutil
from typing import Any


def _money(value: Any) -> str:
    return f"${float(value or 0):,.2f}"


def build_report_html(report_data: dict, all_orders: list[dict]) -> str:
    """Build a complete, printable HTML report from aggregated and raw data."""
    summary = report_data["summary"]
    top_products = report_data["top_products_by_revenue"]
    daily_orders = report_data["orders_per_day_last_7_days"]
    today_label = date.today().strftime("%B %d, %Y")

    top_rows = "\n".join(
        "<tr>"
        f"<td>{escape(str(index))}</td>"
        f"<td>{escape(str(item['product']))}</td>"
        f"<td class=\"number\">{int(item['order_count']):,}</td>"
        f"<td class=\"number\">{_money(item['revenue'])}</td>"
        "</tr>"
        for index, item in enumerate(top_products, start=1)
    ) or '<tr><td colspan="4" class="empty">No product data available.</td></tr>'

    daily_rows = "\n".join(
        "<tr>"
        f"<td>{escape(str(item['date']))}</td>"
        f"<td class=\"number\">{int(item['orders']):,}</td>"
        "</tr>"
        for item in daily_orders
    )

    order_rows = "\n".join(
        "<tr>"
        f"<td>{int(order['id'])}</td>"
        f"<td>{escape(str(order['customer']))}</td>"
        f"<td>{escape(str(order['product']))}</td>"
        f"<td class=\"number\">{_money(order['amount'])}</td>"
        f"<td>{escape(str(order['created_at']))}</td>"
        "</tr>"
        for order in all_orders
    ) or '<tr><td colspan="5" class="empty">No orders found.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Shop Orders Report — {escape(today_label)}</title>
  <style>
    @page {{ size: A4; margin: 16mm 14mm 18mm; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: Arial, Helvetica, sans-serif; color: #202938; font-size: 10pt; margin: 0; }}
    h1 {{ font-size: 25pt; margin: 0 0 4px; color: #14213d; }}
    h2 {{ font-size: 15pt; margin: 22px 0 9px; color: #14213d; }}
    .date {{ color: #667085; margin-bottom: 20px; }}
    .summary {{ display: flex; gap: 12px; margin: 16px 0 22px; }}
    .metric {{ flex: 1; border: 1px solid #d8dee8; border-radius: 7px; padding: 13px 15px; }}
    .metric-label {{ color: #667085; font-size: 9pt; margin-bottom: 6px; }}
    .metric-value {{ font-size: 19pt; font-weight: bold; color: #14213d; }}
    table {{ width: 100%; border-collapse: collapse; margin: 8px 0 18px; }}
    thead {{ display: table-header-group; }}
    tfoot {{ display: table-footer-group; }}
    tr {{ break-inside: avoid; page-break-inside: avoid; }}
    th {{ background: #edf2f8; color: #243247; text-align: left; font-weight: bold; }}
    th, td {{ border: 1px solid #d8dee8; padding: 7px 8px; vertical-align: top; }}
    tbody tr:nth-child(even) {{ background: #f8fafc; }}
    .number {{ text-align: right; white-space: nowrap; }}
    .empty {{ text-align: center; color: #667085; }}
    .section-note {{ color: #667085; font-size: 9pt; margin: -3px 0 7px; }}
    .orders-section {{ margin-top: 24px; }}
    .footer {{ color: #667085; font-size: 8pt; margin-top: 18px; }}
  </style>
</head>
<body>
  <header>
    <h1>Shop Orders Report</h1>
    <div class="date">Generated {escape(today_label)}</div>
  </header>

  <section class="summary">
    <div class="metric">
      <div class="metric-label">Total orders</div>
      <div class="metric-value">{int(summary['total_orders']):,}</div>
    </div>
    <div class="metric">
      <div class="metric-label">Total revenue</div>
      <div class="metric-value">{_money(summary['total_revenue'])}</div>
    </div>
  </section>

  <section>
    <h2>Top 5 Products by Revenue</h2>
    <table>
      <thead><tr><th>#</th><th>Product</th><th class="number">Orders</th><th class="number">Revenue</th></tr></thead>
      <tbody>{top_rows}</tbody>
    </table>
  </section>

  <section>
    <h2>Orders per Day — Last 7 Days</h2>
    <table>
      <thead><tr><th>Date</th><th class="number">Orders</th></tr></thead>
      <tbody>{daily_rows}</tbody>
    </table>
  </section>

  <section class="orders-section">
    <h2>All Orders</h2>
    <p class="section-note">Complete order detail · {len(all_orders):,} records</p>
    <table>
      <thead><tr><th>ID</th><th>Customer</th><th>Product</th><th class="number">Amount</th><th>Order date</th></tr></thead>
      <tbody>{order_rows}</tbody>
    </table>
  </section>
  <div class="footer">Confidential · Generated automatically by the PDF Report Generator</div>
</body>
</html>"""


def render_report_pdf(report_data: dict, all_orders: list[dict], output_path: str | Path) -> Path:
    """Render the report to an A4 PDF using headless Chromium."""
    from playwright.sync_api import sync_playwright

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    html = build_report_html(report_data, all_orders)

    with sync_playwright() as playwright:
        # Prefer a system Chromium when available; otherwise use the browser
        # installed by `playwright install chromium`.
        system_chromium = shutil.which("chromium") or shutil.which("chromium-browser")
        launch_options = {"headless": True}
        if system_chromium:
            launch_options["executable_path"] = system_chromium
        browser = playwright.chromium.launch(**launch_options)
        try:
            page = browser.new_page()
            page.set_content(html, wait_until="networkidle")
            page.pdf(
                path=str(destination),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )
        finally:
            browser.close()

    return destination
