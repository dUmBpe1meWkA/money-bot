from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.database import Database


class DatabaseTest(unittest.TestCase):
    def test_lists_recent_expenses_newest_first(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.add_expense(123, 100, "\u0435\u0434\u0430", "first")
            db.add_expense(123, 250, "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442", "second")

            expenses = db.recent_expenses(123, limit=2)

        self.assertEqual([item["amount"] for item in expenses], [250, 100])
        self.assertEqual(expenses[0]["category"], "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442")

    def test_updates_reminder_time(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")

            db.set_reminder_time(123, "22:30")
            user = db.get_user(123)

        self.assertIsNotNone(user)
        self.assertEqual(user.reminder_time, "22:30")

    def test_undo_last_expense_restores_balance_and_removes_latest_expense(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 1000)
            db.add_expense(123, 100, "\u0435\u0434\u0430", "first")
            db.add_expense(123, 250, "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442", "second")

            undone = db.undo_last_expense(123)
            user = db.get_user(123)
            expenses = db.recent_expenses(123, limit=10)

        self.assertIsNotNone(undone)
        self.assertEqual(undone["amount"], 250)
        self.assertIsNotNone(user)
        self.assertEqual(user.current_balance, 900)
        self.assertEqual([item["amount"] for item in expenses], [100])

    def test_undo_last_expense_returns_none_when_history_is_empty(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")

            undone = db.undo_last_expense(123)

        self.assertIsNone(undone)

    def test_edit_last_expense_updates_amount_category_and_balance(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 1000)
            db.add_expense(123, 100, "\u0435\u0434\u0430", "first")
            db.add_expense(123, 250, "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442", "second")

            edited = db.edit_last_expense(123, 300, "\u0435\u0434\u0430", "fixed")
            user = db.get_user(123)
            expenses = db.recent_expenses(123, limit=10)

        self.assertIsNotNone(edited)
        self.assertEqual(edited["old_amount"], 250)
        self.assertEqual(edited["amount"], 300)
        self.assertEqual(edited["category"], "\u0435\u0434\u0430")
        self.assertIsNotNone(user)
        self.assertEqual(user.current_balance, 600)
        self.assertEqual([item["amount"] for item in expenses], [300, 100])
        self.assertEqual(expenses[0]["category"], "\u0435\u0434\u0430")

    def test_edit_last_expense_returns_none_when_history_is_empty(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")

            edited = db.edit_last_expense(123, 300, "\u0435\u0434\u0430")

        self.assertIsNone(edited)

    def test_updates_budget_mode(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")

            db.set_budget_mode(123, "hard")
            user = db.get_user(123)

        self.assertIsNotNone(user)
        self.assertEqual(user.budget_mode, "hard")

    def test_updates_savings_balance_separately_from_life_balance(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 5000)

            db.set_savings_balance(123, 1000)
            db.add_savings(123, 500)
            user = db.get_user(123)

        self.assertIsNotNone(user)
        self.assertEqual(user.current_balance, 5000)
        self.assertEqual(user.savings_balance, 1500)

    def test_add_income_increases_life_balance(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 2000)

            new_balance = db.add_income(123, 750)
            user = db.get_user(123)

        self.assertEqual(new_balance, 2750)
        self.assertIsNotNone(user)
        self.assertEqual(user.current_balance, 2750)

    def test_add_income_returns_none_when_life_balance_is_unknown(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")

            new_balance = db.add_income(123, 750)
            user = db.get_user(123)

        self.assertIsNone(new_balance)
        self.assertIsNotNone(user)
        self.assertIsNone(user.current_balance)

    def test_undo_last_action_reverts_income(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 2000)
            db.add_income(123, 750)

            undone = db.undo_last_action(123)
            user = db.get_user(123)

        self.assertIsNotNone(undone)
        self.assertEqual(undone["action_type"], "add_income")
        self.assertEqual(undone["amount"], 750)
        self.assertIsNotNone(user)
        self.assertEqual(user.current_balance, 2000)

    def test_undo_last_action_reverts_savings_addition(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_savings_balance(123, 1000)
            db.add_savings(123, 500)

            undone = db.undo_last_action(123)
            user = db.get_user(123)

        self.assertIsNotNone(undone)
        self.assertEqual(undone["action_type"], "add_savings")
        self.assertEqual(undone["amount"], 500)
        self.assertIsNotNone(user)
        self.assertEqual(user.savings_balance, 1000)

    def test_recent_actions_lists_latest_actions_first(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 2000)
            db.add_income(123, 750)
            db.add_savings(123, 500)

            actions = db.recent_actions(123, limit=2)

        self.assertEqual([item["action_type"] for item in actions], ["add_savings", "add_income"])
        self.assertEqual(actions[0]["amount"], 500)
        self.assertEqual(actions[1]["amount"], 750)


if __name__ == "__main__":
    unittest.main()
