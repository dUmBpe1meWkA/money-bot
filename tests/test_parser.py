from datetime import date
import unittest

from app.models import Intent
from app.services.parser import parse_text


class ParserTest(unittest.TestCase):
    def test_understands_expense_without_marker_when_category_goes_first(self) -> None:
        parsed = parse_text("\u043a\u043e\u0444\u0435 250")

        self.assertEqual(parsed.intent, Intent.ADD_EXPENSE)
        self.assertEqual(parsed.amount, 250)
        self.assertEqual(parsed.category, "\u0435\u0434\u0430")

    def test_understands_expense_with_bank_wording(self) -> None:
        parsed = parse_text("\u0441\u043d\u044f\u043b\u0438 300 \u0437\u0430 \u0442\u0430\u043a\u0441\u0438")

        self.assertEqual(parsed.intent, Intent.ADD_EXPENSE)
        self.assertEqual(parsed.amount, 300)
        self.assertEqual(parsed.category, "\u0442\u0440\u0430\u043d\u0441\u043f\u043e\u0440\u0442")

    def test_understands_new_common_categories(self) -> None:
        examples = {
            "\u0430\u043f\u0442\u0435\u043a\u0430 300": "\u0437\u0434\u043e\u0440\u043e\u0432\u044c\u0435",
            "\u0438\u043d\u0442\u0435\u0440\u043d\u0435\u0442 800": "\u0441\u0432\u044f\u0437\u044c",
            "\u0436\u043a\u0445 2500": "\u0434\u043e\u043c",
            "\u043f\u043e\u0434\u043f\u0438\u0441\u043a\u0430 399": "\u043f\u043e\u0434\u043f\u0438\u0441\u043a\u0438",
        }

        for text, category in examples.items():
            with self.subTest(text=text):
                parsed = parse_text(text)
                self.assertEqual(parsed.intent, Intent.ADD_EXPENSE)
                self.assertEqual(parsed.category, category)

    def test_understands_balance_and_nearest_weekday(self) -> None:
        parsed = parse_text(
            "\u0443 \u043c\u0435\u043d\u044f \u0441\u0435\u0439\u0447\u0430\u0441 4200 \u0434\u043e \u043f\u044f\u0442\u043d\u0438\u0446\u044b",
            today=date(2026, 6, 25),
        )

        self.assertEqual(parsed.intent, Intent.SET_BALANCE)
        self.assertEqual(parsed.amount, 4200)
        self.assertEqual(parsed.goal_date, date(2026, 6, 26))

    def test_understands_undo_request(self) -> None:
        parsed = parse_text("\u043e\u0442\u043c\u0435\u043d\u0438")

        self.assertEqual(parsed.intent, Intent.UNDO)
        self.assertEqual(parsed.confidence, 0.95)

    def test_understands_actions_request(self) -> None:
        parsed = parse_text("\u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f")

        self.assertEqual(parsed.intent, Intent.ACTIONS)
        self.assertEqual(parsed.confidence, 0.95)

    def test_understands_top_categories_request(self) -> None:
        parsed = parse_text("\u0442\u043e\u043f")

        self.assertEqual(parsed.intent, Intent.TOP)
        self.assertEqual(parsed.confidence, 0.95)

    def test_understands_categories_request(self) -> None:
        parsed = parse_text("\u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438")

        self.assertEqual(parsed.intent, Intent.CATEGORIES)
        self.assertEqual(parsed.confidence, 0.95)

    def test_understands_edit_last_request(self) -> None:
        parsed = parse_text("\u0438\u0441\u043f\u0440\u0430\u0432\u044c \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u043d\u0430 350")

        self.assertEqual(parsed.intent, Intent.EDIT_LAST)
        self.assertEqual(parsed.amount, 350)

    def test_understands_edit_last_request_with_category(self) -> None:
        parsed = parse_text("\u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 350 \u043a\u043e\u0444\u0435")

        self.assertEqual(parsed.intent, Intent.EDIT_LAST)
        self.assertEqual(parsed.amount, 350)
        self.assertEqual(parsed.category, "\u0435\u0434\u0430")

    def test_understands_budget_mode_request(self) -> None:
        parsed = parse_text("\u0440\u0435\u0436\u0438\u043c \u0436\u0435\u0441\u0442\u043a\u0438\u0439")

        self.assertEqual(parsed.intent, Intent.SET_MODE)
        self.assertEqual(parsed.value, "hard")

    def test_understands_mode_status_request(self) -> None:
        parsed = parse_text("\u0440\u0435\u0436\u0438\u043c")

        self.assertEqual(parsed.intent, Intent.MODE)
        self.assertEqual(parsed.confidence, 0.95)

    def test_understands_add_savings_request(self) -> None:
        parsed = parse_text("\u043e\u0442\u043b\u043e\u0436\u0438\u043b 500")

        self.assertEqual(parsed.intent, Intent.ADD_SAVINGS)
        self.assertEqual(parsed.amount, 500)

    def test_understands_set_savings_request(self) -> None:
        parsed = parse_text("\u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f 10000")

        self.assertEqual(parsed.intent, Intent.SET_SAVINGS)
        self.assertEqual(parsed.amount, 10000)

    def test_understands_text_reminder_time_request(self) -> None:
        parsed = parse_text("\u043d\u0430\u043f\u043e\u043c\u0438\u043d\u0430\u043d\u0438\u0435 22:30")

        self.assertEqual(parsed.intent, Intent.SET_REMINDER)
        self.assertEqual(parsed.value, "22:30")

    def test_understands_goal_date_with_russian_month_name(self) -> None:
        parsed = parse_text(
            "\u0446\u0435\u043b\u044c \u0434\u043e 5 \u0438\u044e\u043b\u044f",
            today=date(2026, 6, 26),
        )

        self.assertEqual(parsed.intent, Intent.SET_GOAL_DATE)
        self.assertEqual(parsed.goal_date, date(2026, 7, 5))

    def test_understands_income_request(self) -> None:
        parsed = parse_text("\u043f\u0440\u0438\u0448\u043b\u043e 1000")

        self.assertEqual(parsed.intent, Intent.ADD_INCOME)
        self.assertEqual(parsed.amount, 1000)

    def test_understands_bank_income_request(self) -> None:
        parsed = parse_text("\u0437\u0430\u0447\u0438\u0441\u043b\u0438\u043b\u0438 500")

        self.assertEqual(parsed.intent, Intent.ADD_INCOME)
        self.assertEqual(parsed.amount, 500)


if __name__ == "__main__":
    unittest.main()
