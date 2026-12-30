"""Offline regression tests for the deterministic dashboard engine."""
import unittest
from io import BytesIO
import pandas as pd
from openpyxl import Workbook
from app.app import (
    synthetic_demo_csv, read_csv, read_excel, normalize_data,
    detect_column, prepare_data, calculate_kpis, execute_analysis, safe_csv,
)

class DataMindTests(unittest.TestCase):
    def test_demo_repeatable_and_analysis_ready(self):
        content = synthetic_demo_csv()
        self.assertEqual(content, synthetic_demo_csv())
        raw, _ = read_csv(content, None, "Auto")
        raw = normalize_data(raw)
        self.assertEqual(len(raw), 240)
        mapping = {field: detect_column(raw.columns, field) for field in
                   ("Order ID", "Order Date", "Customer ID", "Region", "Sales", "Profit")}
        data, invalid = prepare_data(raw, mapping, "%m/%d/%Y")
        self.assertTrue(all(count == 0 for count in invalid.values()))
        kpis = calculate_kpis(data)
        self.assertEqual(kpis["orders"], 240)
        self.assertAlmostEqual(kpis["revenue"], data["Sales"].sum())
        plan = {"operation": "total", "metric": "revenue", "dimension": "none",
                "filters": [], "limit": 1, "language": "en"}
        result = execute_analysis(data, plan)
        self.assertAlmostEqual(result["value"], kpis["revenue"])

    def test_excel_duplicate_headers_rejected(self):
        wb = Workbook()
        wb.active.append(["Sales", "Sales"])
        wb.active.append([10, 20])
        buf = BytesIO()
        wb.save(buf)
        with self.assertRaisesRegex(ValueError, "Duplicate Excel"):
            read_excel(buf.getvalue(), wb.active.title)

    def test_distinct_orders_and_incomplete_ratio(self):
        data = pd.DataFrame({"Order ID": ["A", "A", "B"], "Sales": [30, 20, 50],
                             "Profit": [10, None, 5]})
        result = calculate_kpis(data)
        self.assertEqual(result["orders"], 2)
        self.assertEqual(result["aov"], 50)
        self.assertIsNone(result["margin"])

    def test_csv_escapes_formulas(self):
        output = safe_csv(pd.DataFrame({"item": ["=1+1"]})).decode("utf-8-sig")
        self.assertIn("'=1+1", output)

if __name__ == "__main__":
    unittest.main()
