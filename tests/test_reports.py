from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import io
import unittest

from app.database import Database
from app.services.reports import (
    build_csv,
    build_monthly_summary,
    build_weekly_summary,
    format_top_categories,
)


class ReportsTest(unittest.TestCase):
    def test_weekly_summary_counts_total_average_and_categories(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.add_expense(
                123,
                100,
                "\u0435\u0434\u0430",
                "old",
                created_at=datetime(2026, 6, 10, 12, 0, 0),
            )
            db.add_expense(
                123,
                700,
                "\u0435\u0434\u0430",
                "lunch",
                created_at=datetime(2026, 6, 24, 12, 0, 0),
            )
            db.add_expense(
                123,
                300,
                "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442",
                "taxi",
                created_at=datetime(2026, 6, 25, 12, 0, 0),
            )

            summary = build_weekly_summary(db, 123, today=date(2026, 6, 25))

        self.assertEqual(summary.total, 1000)
        self.assertEqual(summary.daily_average, 143)
        self.assertEqual(summary.by_category[0], ("\u0435\u0434\u0430", 700))
        self.assertEqual(summary.by_category[1], ("\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442", 300))

    def test_build_csv_contains_expenses_in_stable_columns(self) -> None:
        rows = [
            {
                "created_at": "2026-06-25T12:00:00",
                "amount": 700,
                "category": "\u0435\u0434\u0430",
                "comment": "\u043e\u0431\u0435\u0434",
            }
        ]

        content = build_csv(rows)
        parsed = list(csv.DictReader(io.StringIO(content)))

        self.assertEqual(parsed[0]["created_at"], "2026-06-25T12:00:00")
        self.assertEqual(parsed[0]["amount"], "700")
        self.assertEqual(parsed[0]["category"], "\u0435\u0434\u0430")
        self.assertEqual(parsed[0]["comment"], "\u043e\u0431\u0435\u0434")

    def test_monthly_summary_uses_current_calendar_month(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.add_expense(
                123,
                900,
                "\u0435\u0434\u0430",
                "old month",
                created_at=datetime(2026, 5, 31, 12, 0, 0),
            )
            db.add_expense(
                123,
                700,
                "\u0435\u0434\u0430",
                "lunch",
                created_at=datetime(2026, 6, 1, 12, 0, 0),
            )
            db.add_expense(
                123,
                300,
                "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442",
                "taxi",
                created_at=datetime(2026, 6, 25, 12, 0, 0),
            )

            summary = build_monthly_summary(db, 123, today=date(2026, 6, 25))

        self.assertEqual(summary.start_date, date(2026, 6, 1))
        self.assertEqual(summary.end_date, date(2026, 6, 25))
        self.assertEqual(summary.total, 1000)
        self.assertEqual(summary.daily_average, 40)
        self.assertEqual(summary.by_category[0], ("\u0435\u0434\u0430", 700))

    def test_format_top_categories_shows_amounts_and_percentages(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.add_expense(
                123,
                700,
                "\u0435\u0434\u0430",
                "lunch",
                created_at=datetime(2026, 6, 1, 12, 0, 0),
            )
            db.add_expense(
                123,
                300,
                "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442",
                "taxi",
                created_at=datetime(2026, 6, 25, 12, 0, 0),
            )

            summary = build_monthly_summary(db, 123, today=date(2026, 6, 25))
            report = format_top_categories(summary)

        self.assertIn("\u0422\u043e\u043f \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0439", report)
        self.assertIn("\u0435\u0434\u0430: 700", report)
        self.assertIn("70%", report)
        self.assertIn("\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442: 300", report)
        self.assertIn("30%", report)


if __name__ == "__main__":
    unittest.main()
