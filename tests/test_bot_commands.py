import asyncio
import unittest

from app.services.bot_commands import build_bot_commands, configure_bot_menu


class BotCommandsTest(unittest.TestCase):
    def test_build_bot_commands_contains_main_menu_commands(self) -> None:
        commands = build_bot_commands()
        command_names = [item.command for item in commands]

        self.assertIn("status", command_names)
        self.assertIn("add_expense", command_names)
        self.assertIn("add_income", command_names)
        self.assertIn("events", command_names)
        self.assertIn("undo", command_names)
        self.assertIn("backup", command_names)
        self.assertIn("categories", command_names)
        self.assertLessEqual(len(commands), 100)

    def test_configure_bot_menu_returns_false_when_telegram_call_fails(self) -> None:
        class FailingBot:
            async def set_my_commands(self, commands) -> None:
                raise TimeoutError("telegram timeout")

            async def set_chat_menu_button(self, menu_button) -> None:
                raise AssertionError("should not be called after failure")

        async def run() -> bool:
            return await configure_bot_menu(
                FailingBot(),
                make_command=lambda item: item,
                menu_button=object(),
                log_errors=False,
            )

        self.assertFalse(asyncio.run(run()))

    def test_configure_bot_menu_returns_false_when_telegram_call_times_out(self) -> None:
        class SlowBot:
            async def set_my_commands(self, commands) -> None:
                await asyncio.sleep(0.05)

            async def set_chat_menu_button(self, menu_button) -> None:
                raise AssertionError("should not be called after timeout")

        async def run() -> bool:
            return await configure_bot_menu(
                SlowBot(),
                make_command=lambda item: item,
                menu_button=object(),
                log_errors=False,
                timeout_seconds=0.01,
            )

        self.assertFalse(asyncio.run(run()))

    def test_configure_bot_menu_returns_true_when_commands_are_set(self) -> None:
        class WorkingBot:
            def __init__(self) -> None:
                self.commands = None
                self.menu_button = None

            async def set_my_commands(self, commands) -> None:
                self.commands = commands

            async def set_chat_menu_button(self, menu_button) -> None:
                self.menu_button = menu_button

        bot = WorkingBot()

        async def run() -> bool:
            return await configure_bot_menu(
                bot,
                make_command=lambda item: item,
                menu_button="commands",
            )

        self.assertTrue(asyncio.run(run()))
        self.assertIsNotNone(bot.commands)
        self.assertEqual(bot.menu_button, "commands")


if __name__ == "__main__":
    unittest.main()
