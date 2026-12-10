"""Automated unit and API integration tests for FinLedger Expense Tracker."""

import os
import tempfile
import unittest

from app import create_app
from config import Config


class ExpenseTrackerTestCase(unittest.TestCase):
    """Test suite covering pages, categories, transactions, dashboard, reports, and CSV export."""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")

        class TestConfig(Config):
            TESTING = True
            DATABASE_PATH = self.db_path

        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_html_pages_render(self):
        for path in ("/", "/transactions", "/categories", "/reports"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Failed rendering {path}")

    def test_default_categories_seeded(self):
        res = self.client.get("/api/categories")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()["data"]
        income = [c["name"] for c in data if c["type"] == "income"]
        expense = [c["name"] for c in data if c["type"] == "expense"]
        self.assertEqual(set(income), {"Salary", "Freelance", "Business", "Other"})
        self.assertEqual(
            set(expense),
            {"Food", "Transport", "Shopping", "Bills", "Entertainment", "Healthcare", "Education", "Other"},
        )

    def test_custom_category_create_and_delete(self):
        # Create custom category
        res = self.client.post(
            "/api/categories",
            json={"name": "Subscriptions", "type": "expense"},
        )
        self.assertEqual(res.status_code, 201)
        cat_id = res.get_json()["data"]["id"]

        # Duplicate should fail with 400
        dup = self.client.post(
            "/api/categories",
            json={"name": "Subscriptions", "type": "expense"},
        )
        self.assertEqual(dup.status_code, 400)

        # Delete custom category
        del_res = self.client.delete(f"/api/categories/{cat_id}")
        self.assertEqual(del_res.status_code, 200)

        # Default category cannot be deleted
        cats = self.client.get("/api/categories").get_json()["data"]
        default_id = next(c["id"] for c in cats if c["is_default"] == 1)
        prot = self.client.delete(f"/api/categories/{default_id}")
        self.assertEqual(prot.status_code, 400)

    def test_transaction_crud_and_validation(self):
        # Invalid amount
        bad = self.client.post(
            "/api/transactions",
            json={
                "type": "expense",
                "amount": -10,
                "category": "Food",
                "description": "Invalid",
                "date": "2026-12-01",
            },
        )
        self.assertEqual(bad.status_code, 400)

        # Create income
        inc = self.client.post(
            "/api/transactions",
            json={
                "type": "income",
                "amount": 3500.00,
                "category": "Salary",
                "description": "December paycheck",
                "date": "2026-12-01",
            },
        )
        self.assertEqual(inc.status_code, 201)
        inc_id = inc.get_json()["data"]["id"]

        # Create expense
        exp = self.client.post(
            "/api/transactions",
            json={
                "type": "expense",
                "amount": 125.50,
                "category": "Food",
                "description": "Weekly groceries",
                "date": "2026-12-05",
            },
        )
        self.assertEqual(exp.status_code, 201)
        exp_id = exp.get_json()["data"]["id"]

        # Get single
        single = self.client.get(f"/api/transactions/{exp_id}")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.get_json()["data"]["category"], "Food")

        # Update
        upd = self.client.put(
            f"/api/transactions/{exp_id}",
            json={
                "type": "expense",
                "amount": 150.00,
                "category": "Shopping",
                "description": "Updated groceries & supplies",
                "date": "2026-12-05",
            },
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.get_json()["data"]["amount"], 150.0)

        # Search & filter
        search_res = self.client.get("/api/transactions?search=supplies&type=expense")
        self.assertEqual(len(search_res.get_json()["data"]), 1)

        # Dashboard stats
        dash = self.client.get("/api/dashboard").get_json()["data"]
        self.assertEqual(dash["summary"]["total_income"], 3500.0)
        self.assertEqual(dash["summary"]["total_expenses"], 150.0)
        self.assertEqual(dash["summary"]["current_balance"], 3350.0)
        self.assertEqual(dash["summary"]["transaction_count"], 2)

        # Reports & CSV export
        rep = self.client.get("/api/reports?month=2026-12").get_json()["data"]
        self.assertEqual(rep["totals"]["net_balance"], 3350.0)

        csv_res = self.client.get("/api/export?month=2026-12")
        self.assertEqual(csv_res.status_code, 200)
        csv_text = csv_res.get_data(as_text=True)
        self.assertIn("ID,Date,Type,Category,Amount,Description,Created At", csv_text)
        self.assertIn("December paycheck", csv_text)

        # Delete
        del_res = self.client.delete(f"/api/transactions/{inc_id}")
        self.assertEqual(del_res.status_code, 200)
        missing = self.client.get(f"/api/transactions/{inc_id}")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
