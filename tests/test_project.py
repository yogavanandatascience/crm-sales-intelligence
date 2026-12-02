"""Integration tests for the public Maven challenge extract and its generated reports."""

import csv
import unittest

import duckdb
from openpyxl import load_workbook
from PIL import Image

from pipeline import ROOT, load_sources


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = ROOT / "output"
        cls.db = duckdb.connect(str(cls.output / "crm.duckdb"), read_only=True)
        with (ROOT / "data/raw/sales_pipeline.csv").open() as source:
            cls.raw = list(csv.DictReader(source))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_source_counts_and_cleaning(self):
        frames, _, aliases = load_sources(ROOT / "data/raw")
        self.assertEqual({key: len(frame) for key, frame in frames.items()},
                         {"accounts": 85, "products": 7, "sales_teams": 35,
                          "sales_pipeline": 8800, "data_dictionary": 21})
        self.assertEqual(aliases, 1480)
        self.assertNotIn("GTXPro", set(frames["sales_pipeline"]["product"]))

    def test_missing_source_message(self):
        with self.assertRaisesRegex(ValueError, "sales_pipeline.csv"):
            load_sources(ROOT / "tests")

    def test_join_grain(self):
        actual = self.db.execute("""
            SELECT count(*), count(DISTINCT opportunity_id), count(*) FILTER (WHERE account IS NULL)
            FROM opportunity_detail
        """).fetchone()
        self.assertEqual(actual, (len(self.raw), len(self.raw), sum(not row["account"] for row in self.raw)))

    def test_independent_kpi_reconciliation(self):
        won = [int(row["close_value"]) for row in self.raw if row["deal_stage"] == "Won"]
        lost = sum(row["deal_stage"] == "Lost" for row in self.raw)
        result = self.db.execute("SELECT * FROM rpt_kpis").fetchone()
        self.assertEqual(result, (len(self.raw), len(won), lost, len(self.raw)-len(won)-lost,
                                  round(100*len(won)/(len(won)+lost), 2), round(100*lost/(len(won)+lost), 2),
                                  sum(won), round(sum(won)/len(won), 2)))

    def test_all_sql_and_csv_exports(self):
        queries = sorted((ROOT / "sql").glob("[0-9]*.sql"))
        self.assertEqual(len(queries), 14)
        for path in queries:
            with self.subTest(query=path.stem):
                result = self.db.execute(path.read_text()).fetchall()
                with (self.output / "tableau" / f"{path.stem[3:]}.csv").open() as handle:
                    exported = list(csv.DictReader(handle))
                self.assertTrue(result)
                self.assertEqual(len(result), len(exported))

    def test_workbook_kpis_and_charts(self):
        book = load_workbook(self.output / "crm_sales_report.xlsx")
        try:
            self.assertEqual(tuple(c.value for c in book["Kpis"][2]), self.db.execute("SELECT * FROM rpt_kpis").fetchone())
            self.assertEqual(len(book.sheetnames), 15)
            self.assertEqual(sum(len(book[name]._charts) for name in book.sheetnames), 3)
        finally:
            book.close()

    def test_dashboard_contains_all_panels_and_verified_kpis(self):
        html = (self.output / "dashboard.html").read_text()
        total, win_rate, revenue, average = self.db.execute(
            "SELECT opportunities, win_rate_pct, won_revenue, avg_won_deal FROM rpt_kpis"
        ).fetchone()
        for value in (f"{total:,}", f"{win_rate:.2f}%", f"${revenue:,.0f}", f"${average:,.2f}"):
            self.assertIn(f"<strong>{value}</strong>", html)
        self.assertEqual(html.count("Plotly.newPlot("), 10)
        self.assertEqual(html.count("<section"), 3)
        self.assertNotIn('<script src="https://cdn.plot.ly', html)

    def test_preview_image(self):
        with Image.open(ROOT / "docs/sales_distributions.png") as image:
            self.assertEqual(image.format, "PNG")
            image.verify()

    def test_report_matches_kpis(self):
        kpi = self.db.execute("SELECT won, lost, win_rate_pct, won_revenue FROM rpt_kpis").fetchone()
        report = (ROOT / "docs/executive_report.md").read_text()
        for value in (f"{kpi[0]:,}", f"{kpi[1]:,}", f"{kpi[2]:.2f}%", f"${kpi[3]:,.0f}"):
            self.assertIn(value, report)
