from io import BytesIO
from pathlib import Path
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from app.app import build_report
from src.ai_assistant import execute_analysis
from src.data_cleaning import COLUMN_ALIASES, detect_column, normalize_data, prepare_data
from src.data_loader import read_csv, read_excel, safe_csv
from src.metrics import calculate_kpis

ROOT = Path(__file__).resolve().parents[1]


def prepare(content):
    raw, _ = read_csv(content, None, "Auto")
    raw = normalize_data(raw)
    mapping = {field: name for field in COLUMN_ALIASES
               if (name := detect_column(raw.columns, field))}
    return prepare_data(raw, mapping, "%d/%m/%Y")


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.data, _ = prepare((ROOT / "examples/demo_sales.csv").read_bytes())
        self.plan = dict(operation="total", dimension="none", metric="profit",
                         filters=[], language="ar", limit=1)

    def test_distinct_orders(self):
        metrics = calculate_kpis(self.data)
        self.assertEqual(len(self.data), 12)
        self.assertEqual(metrics["orders"], 11)
        self.assertAlmostEqual(metrics["aov"], 2000 / 11)
        self.assertAlmostEqual(metrics["margin"], 18.5)

    def test_filtered_report_and_assistant(self):
        west = self.data[self.data.Region == "West"]
        self.assertEqual(execute_analysis(west, self.plan)["value"], 165)
        report = build_report(west, "<sample>", "$")
        self.assertIn("$165.00", report)
        self.assertIn("&lt;sample&gt;", report)

    def test_missing_sales(self):
        data, invalid = prepare("المبيعات;الربح;رقم الطلب\n100;10;01\nbad;5;02".encode())
        self.assertEqual(invalid["Sales"], 1)
        self.assertEqual(data["Order ID"].iloc[0], "01")
        self.assertIsNone(calculate_kpis(data)["margin"])
        with self.assertRaisesRegex(ValueError, "missing"):
            execute_analysis(data, dict(self.plan, metric="revenue"))

    def test_zero_revenue(self):
        self.data["Sales"] = 0
        self.assertIsNone(calculate_kpis(self.data)["margin"])

    def test_invalid_plan(self):
        with self.assertRaises(ValueError):
            execute_analysis(self.data, dict(self.plan, metric=[]))

    def test_excel_headers(self):
        for header in [["Sales", "Profit"], ["Sales", "Sales"]]:
            with self.subTest(header=header):
                stream = BytesIO()
                pd.DataFrame([[100, 20]], columns=header).to_excel(stream, index=False)
                if header[1] == "Sales":
                    with self.assertRaisesRegex(ValueError, "Duplicate"):
                        read_excel(stream.getvalue(), "Sheet1")
                else:
                    self.assertEqual(read_excel(stream.getvalue(), "Sheet1").iloc[0].tolist(),
                                     ["100", "20"])

    def test_export(self):
        csv = safe_csv(pd.DataFrame({"=name": ["+1"], "Profit": [-5]}))
        self.assertEqual(csv.decode("utf-8-sig").splitlines(), ["'=name,Profit", "'+1,-5"])

    def test_dashboard(self):
        app = AppTest.from_file(str(ROOT / "app/app.py"), default_timeout=30).run()
        self.assertFalse(app.exception or app.error)
        self.assertEqual(app.metric[0].value, "$2,000.00")
        region = next(widget for widget in app.multiselect if widget.label == "Region")
        region.select("West").run()
        self.assertFalse(app.exception or app.error)
        self.assertEqual(app.metric[1].value, "$165.00")
