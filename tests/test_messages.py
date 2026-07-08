import unittest

from pathlib import Path

from app.services.backups import BackupVerification
from app.services.messages import (
    backup_saved,
    format_actions,
    format_categories,
    format_mode,
    format_today_report,
    undo_action_saved,
)


class MessagesTest(unittest.TestCase):
    def test_today_report_includes_expense_list_and_category_totals(self) -> None:
        expenses = [
            {
                "created_at": "2026-06-25T12:00:00",
                "amount": 700,
                "category": "\u0435\u0434\u0430",
                "comment": "lunch",
            },
            {
                "created_at": "2026-06-25T13:00:00",
                "amount": 300,
                "category": "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442",
                "comment": "taxi",
            },
        ]
        categories = [
            {"category": "\u0435\u0434\u0430", "total": 700},
            {"category": "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442", "total": 300},
        ]

        report = format_today_report(expenses, categories)

        self.assertIn("\u0420\u0430\u0441\u0445\u043e\u0434\u044b \u0441\u0435\u0433\u043e\u0434\u043d\u044f:", report)
        self.assertIn("2026-06-25 12:00", report)
        self.assertIn("\u041f\u043e \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f\u043c:", report)
        self.assertIn("\u0435\u0434\u0430: 700", report)
        self.assertIn("\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442: 300", report)

    def test_undo_action_saved_formats_income_rollback(self) -> None:
        message = undo_action_saved(
            {
                "action_type": "add_income",
                "amount": 750,
                "old_balance": 2000,
            }
        )

        self.assertIn("\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043f\u043e\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435", message)
        self.assertIn("750", message)
        self.assertIn("2000", message)

    def test_undo_action_saved_formats_savings_rollback(self) -> None:
        message = undo_action_saved(
            {
                "action_type": "add_savings",
                "amount": 500,
                "old_savings": 1000,
            }
        )

        self.assertIn("\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f", message)
        self.assertIn("500", message)
        self.assertIn("1000", message)

    def test_format_actions_shows_latest_user_actions(self) -> None:
        actions = [
            {
                "action_type": "add_savings",
                "amount": 500,
                "created_at": "2026-06-25T12:01:00",
            },
            {
                "action_type": "add_income",
                "amount": 750,
                "created_at": "2026-06-25T12:00:00",
            },
        ]

        message = format_actions(actions)

        self.assertIn("\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f:", message)
        self.assertIn("2026-06-25 12:01", message)
        self.assertIn("\u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f +500", message)
        self.assertIn("\u043f\u043e\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 +750", message)

    def test_backup_saved_includes_verification_status(self) -> None:
        message = backup_saved(
            BackupVerification(
                path=Path("/app/backups/money_bot_20260625_230000.sqlite3"),
                ok=True,
                integrity="ok",
                size_bytes=32768,
            )
        )

        self.assertIn("integrity_check: ok", message)
        self.assertIn("32768", message)

    def test_format_mode_explains_current_budget_mode(self) -> None:
        message = format_mode("hard", balance=5000, reserve_amount=1000)

        self.assertIn("\u0420\u0435\u0436\u0438\u043c: \u0436\u0435\u0441\u0442\u043a\u0438\u0439", message)
        self.assertIn("80%", message)
        self.assertIn("1000", message)

    def test_format_categories_lists_common_categories(self) -> None:
        message = format_categories()

        self.assertIn("\u041a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438", message)
        self.assertIn("\u0437\u0434\u043e\u0440\u043e\u0432\u044c\u0435", message)
        self.assertIn("\u0441\u0432\u044f\u0437\u044c", message)
        self.assertIn("\u043f\u043e\u0434\u043f\u0438\u0441\u043a\u0438", message)


if __name__ == "__main__":
    unittest.main()
