"""Regression tests for delivery reporting and local SQLite storage."""

import json
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tracker_core import (summarize, daily_earnings, filter_records,
                          report_series, monthly_goal_progress)
from desktop_release import DeliveryDatabase


def record(day="2026-12-03", earnings=700, fuel=100, expenses=50, hours=5, id=1):
    return dict(id=id, date=day, earnings=earnings, fuel=fuel,
                expenses=expenses, hours=hours)


class ReportingTests(unittest.TestCase):
    def test_empty_summary(self):
        self.assertEqual(summarize([]),
                         dict(earnings=0, expenses=0, profit=0, hourly=0))

    def test_summary_weights_hourly_profit_by_total_hours(self):
        rows = [record(), record(earnings=300, fuel=20, expenses=30, hours=2)]
        self.assertEqual(summarize(rows),
                         dict(earnings=1000, expenses=200, profit=800, hourly=800/7))

    def test_loss_and_zero_hours(self):
        self.assertEqual(summarize([record(earnings=20, hours=0)])["profit"], -130)
        self.assertEqual(summarize([record(hours=0)])["hourly"], 0)

    def test_daily_earnings_window_and_duplicate_dates(self):
        rows = [record(), record(earnings=300), record(day="2026-11-29"),
                record(day="2026-12-07")]
        totals = daily_earnings(rows, date(2026, 12, 6))
        self.assertEqual(len(totals), 7)
        self.assertEqual(next(iter(totals)), "2026-11-30")
        self.assertEqual(totals["2026-12-03"], 1000)
        self.assertEqual(totals["2026-12-06"], 0)
        self.assertEqual(sum(totals.values()), 1000)
        with self.assertRaises(ValueError):
            daily_earnings(rows, days=0)

    def test_week_month_and_search(self):
        today = date(2026, 12, 3)
        rows = [record(day="2026-11-30", id=1), record(day="2026-12-01", id=2),
                record(day="2026-12-01", id=3), record(day="2026-12-04", id=4),
                record(day="invalid", id=5)]
        self.assertEqual([r["id"] for r in filter_records(rows, period="This week", today=today)], [3, 2, 1])
        self.assertEqual([r["id"] for r in filter_records(rows, period="This month", today=today)], [3, 2])
        self.assertEqual([r["id"] for r in filter_records(rows, query=" 12-01 ")], [3, 2])
        with self.assertRaises(ValueError):
            filter_records(rows, period="Unknown")


    def test_today_filter(self):
        rows = [record(day="2026-12-03"), record(day="2026-12-04")]
        self.assertEqual(filter_records(rows, period="Today", today=date(2026, 12, 3)), rows[:1])

    def test_daily_series_includes_expenses_and_negative_profit(self):
        rows = [record(earnings=50), record(day="2026-12-04")]
        series = report_series(rows, "This month", date(2026, 12, 3))
        self.assertEqual([label for label, _ in series], ["12/01", "12/02", "12/03"])
        self.assertEqual(series[-1][1]["profit"], -100)
        self.assertEqual(series[-1][1]["expenses"], 150)
        self.assertEqual(series[0][1]["earnings"], 0)

    def test_all_dates_series_uses_twelve_months(self):
        rows = [record(day="2025-12-01"), record(day="2026-01-01"),
                record(day="2026-12-03"), record(day="2026-12-04")]
        series = report_series(rows, "All dates", date(2026, 12, 3))
        self.assertEqual(len(series), 12)
        self.assertEqual(series[0][1]["earnings"], 700)
        self.assertEqual(series[-1][1]["earnings"], 700)
        self.assertEqual(sum(s["earnings"] for _, s in series), 1400)

    def test_monthly_goal_uses_net_profit(self):
        rows = [record(), record(day="2026-11-30"), record(day="2026-12-04")]
        today = date(2026, 12, 3)
        self.assertEqual(monthly_goal_progress(rows, 1000, today), (550, 450, 55))
        self.assertEqual(monthly_goal_progress(rows, 0, today), (550, 0, 0))
        self.assertEqual(monthly_goal_progress(rows, 500, today)[1], 0)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db_path = Path(self.folder.name) / "test.db"
        self.legacy_path = Path(self.folder.name) / "legacy.json"

    def open_db(self):
        db = DeliveryDatabase(self.db_path, self.legacy_path)
        self.addCleanup(db.close)
        return db

    def test_create_read_update_delete(self):
        db = self.open_db()
        db.add(record())
        row = db.get_all()[0]
        self.assertEqual(row["earnings"], 700)
        db.update(row["id"], record(earnings=900))
        self.assertEqual(db.get_all()[0]["earnings"], 900)
        db.delete(row["id"])
        self.assertEqual(db.get_all(), [])

    def test_reject_negative_values(self):
        db = self.open_db()
        with self.assertRaises(sqlite3.IntegrityError):
            db.add(record(fuel=-1))
        self.assertEqual(db.get_all(), [])

    def test_legacy_import_only_once(self):
        self.legacy_path.write_text(json.dumps([record()]), encoding="utf-8")
        db = DeliveryDatabase(self.db_path, self.legacy_path)
        try:
            self.assertEqual(len(db.get_all()), 1)
        finally:
            db.close()
        self.assertEqual(len(self.open_db().get_all()), 1)

    def test_invalid_import_is_atomic(self):
        self.legacy_path.write_text(json.dumps([record(), record(hours=-1)]), encoding="utf-8")
        with self.assertRaises(ValueError):
            DeliveryDatabase(self.db_path, self.legacy_path)
        self.legacy_path.write_text(json.dumps([record()]), encoding="utf-8")
        self.assertEqual(len(self.open_db().get_all()), 1)


    def test_goal_persists_and_can_be_cleared(self):
        db = self.open_db()
        self.assertEqual(db.get_goal(), 0)
        db.set_goal(12000)
        reopened = self.open_db()
        self.assertEqual(reopened.get_goal(), 12000)
        reopened.set_goal(0)
        self.assertEqual(db.get_goal(), 0)
        with self.assertRaises(ValueError):
            db.set_goal(float("nan"))

    def test_backup_is_independent_and_unique(self):
        db = self.open_db()
        db.add(record())
        db.set_goal(12000)
        first = db.backup(self.folder.name)
        db.add(record())
        second = db.backup(self.folder.name)
        self.assertNotEqual(first, second)
        conn = sqlite3.connect(first)
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT value FROM app_settings WHERE key='monthly_goal'").fetchone()[0], "12000")
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
