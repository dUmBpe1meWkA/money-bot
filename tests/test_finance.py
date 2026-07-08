from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.database import Database
from app.services.finance import calculate_status, normalize_category


class FinanceTest(unittest.TestCase):
    def test_hard_mode_keeps_twenty_percent_reserve_in_daily_limit(self) -> None:
        with TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "money.sqlite3"))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 10000)
            db.set_goal_date(123, date(2026, 6, 29))
            db.set_budget_mode(123, "hard")

            status = calculate_status(db, 123, today=date(2026, 6, 25))

        self.assertEqual(status.daily_limit, 1600)
        self.assertEqual(status.budget_mode, "hard")
        self.assertEqual(status.reserve_amount, 2000)

    def test_normalize_category_recognizes_common_spending_words(self) -> None:
        examples = {
            "\u0430\u043f\u0442\u0435\u043a\u0430": "\u0437\u0434\u043e\u0440\u043e\u0432\u044c\u0435",
            "\u0438\u043d\u0442\u0435\u0440\u043d\u0435\u0442": "\u0441\u0432\u044f\u0437\u044c",
            "\u0436\u043a\u0445": "\u0434\u043e\u043c",
            "\u043f\u043e\u0434\u043f\u0438\u0441\u043a\u0430": "\u043f\u043e\u0434\u043f\u0438\u0441\u043a\u0438",
            "\u043a\u0440\u043e\u0441\u0441\u043e\u0432\u043a\u0438": "\u043e\u0434\u0435\u0436\u0434\u0430",
            "\u0437\u0430\u043f\u0440\u0430\u0432\u043a\u0430": "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442",
            "\u0441\u0430\u043c\u043e\u043a\u0430\u0442": "\u043f\u0440\u043e\u0434\u0443\u043a\u0442\u044b",
        }

        for word, category in examples.items():
            with self.subTest(word=word):
                self.assertEqual(normalize_category(word), category)


if __name__ == "__main__":
    unittest.main()
