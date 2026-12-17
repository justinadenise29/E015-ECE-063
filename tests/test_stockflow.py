import csv
import io
import tempfile
import unittest
from unittest.mock import patch

from backend import engine


class StockFlowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        reports = patch.object(engine, "OUT", directory.name)
        reports.start()
        self.addCleanup(reports.stop)
        from app import app

        self.inventory = engine.InventoryEngine()
        self.inventory.load_all()
        active = patch("app.engine", self.inventory)
        active.start()
        self.addCleanup(active.stop)
        report_route = patch("app.OUT", directory.name)
        report_route.start()
        self.addCleanup(report_route.stop)
        self.client = app.test_client()

    def test_dashboard_loads_sample(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        summary = self.client.get("/api/summary").get_json()
        self.assertEqual(summary["branches"], 6)
        self.assertEqual(summary["products"], 80)
        self.assertEqual(summary["stock_lines"], 480)

    def test_replenishment_requires_date(self):
        self.assertEqual(self.client.post("/api/replenish", json={}).status_code, 400)

    def test_transfer_rules_and_stock_conservation(self):
        before = self.inventory.summary()["total_units"]
        self.inventory.replenish("2026-10-12")
        self.assertTrue(self.inventory.transfers)
        for row in self.inventory.transfers:
            sku = self.inventory.skus[row["sku_code"]]
            self.assertEqual(row["qty"] % sku["pack_size"], 0)
            self.assertGreaterEqual(row["qty"] * sku["unit_cost"], 500)
        self.assertEqual(before, self.inventory.summary()["total_units"])
        for row in self.inventory.positions:
            balance = row["opening_stock"] + row["transfer_in"] - row["transfer_out"]
            self.assertEqual(balance, row["closing_stock"])

    def test_delivery_can_only_be_received_once(self):
        rid, order = next(iter(self.inventory.reorders.items()))
        stock = self.inventory.stock[order["branch_id"], order["sku_code"]]
        expected = stock["stock_qty"] + order["qty"]
        self.assertTrue(self.inventory.receive(rid, "2026-10-13"))
        self.assertFalse(self.inventory.receive(rid, "2026-10-13"))
        self.assertEqual(stock["stock_qty"], expected)

    def test_workflow_exports_three_nights_and_logs_invalid_receipt(self):
        self.assertEqual(self.client.post("/api/run-sample").status_code, 200)
        with self.client.get("/api/reports/stock_position.csv") as response:
            rows = list(csv.DictReader(io.StringIO(response.data.decode())))
        self.assertEqual(len(rows), 3 * 480)
        self.assertEqual({r["run_date"] for r in rows},
                         {"2026-10-12", "2026-10-13", "2026-10-14"})
        self.assertTrue(any("RO-0999" in e["command"] for e in self.inventory.errors))
