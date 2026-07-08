import unittest

from app.services.keyboards import MAIN_KEYBOARD_ROWS, main_keyboard


class KeyboardsTest(unittest.TestCase):
    def test_main_keyboard_contains_quick_actions(self) -> None:
        keyboard = main_keyboard()
        labels = [button.text for row in keyboard.keyboard for button in row]

        self.assertEqual(labels, [label for row in MAIN_KEYBOARD_ROWS for label in row])
        self.assertIn("/status", labels)
        self.assertIn("/today", labels)
        self.assertIn("/top", labels)
        self.assertIn("/undo", labels)
        self.assertTrue(keyboard.resize_keyboard)


if __name__ == "__main__":
    unittest.main()
