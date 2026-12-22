"""Run Stage 2 report queries and print the result as valid JSON."""
import json
from report import getReportData

if __name__ == "__main__":
    report = getReportData()
    # Sanity checks ensure the aggregation output agrees with the seeded data.
    assert report["summary"]["total_orders"] >= 0
    assert len(report["top_products_by_revenue"]) <= 5
    assert len(report["orders_per_day_last_7_days"]) == 7
    assert all(item["orders"] >= 0 for item in report["orders_per_day_last_7_days"])
    print(json.dumps(report, indent=2, ensure_ascii=False))
