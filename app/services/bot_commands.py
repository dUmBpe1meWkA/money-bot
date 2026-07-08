from dataclasses import dataclass
import asyncio
import logging
from typing import Callable, TypeVar


TCommand = TypeVar("TCommand")


@dataclass(frozen=True)
class BotMenuCommand:
    command: str
    description: str


def build_bot_commands() -> list[BotMenuCommand]:
    return [
        BotMenuCommand("start", "запуск и подсказка"),
        BotMenuCommand("help", "список команд"),
        BotMenuCommand("status", "текущий статус"),
        BotMenuCommand("set_balance", "задать остаток"),
        BotMenuCommand("add_income", "добавить пополнение"),
        BotMenuCommand("set_goal_date", "задать дату цели"),
        BotMenuCommand("add_expense", "записать расход"),
        BotMenuCommand("edit_last", "исправить последний расход"),
        BotMenuCommand("undo", "откатить последнее действие"),
        BotMenuCommand("mode", "текущий режим бюджета"),
        BotMenuCommand("today", "траты сегодня"),
        BotMenuCommand("history", "последние расходы"),
        BotMenuCommand("events", "последние действия"),
        BotMenuCommand("week", "отчет за неделю"),
        BotMenuCommand("month", "отчет за месяц"),
        BotMenuCommand("top", "топ категорий месяца"),
        BotMenuCommand("categories", "список категорий"),
        BotMenuCommand("export_csv", "выгрузить CSV"),
        BotMenuCommand("savings", "показать накопления"),
        BotMenuCommand("set_savings", "задать накопления"),
        BotMenuCommand("add_savings", "добавить накопления"),
        BotMenuCommand("set_mode", "режим бюджета"),
        BotMenuCommand("set_reminder", "время напоминания"),
        BotMenuCommand("backup", "сделать бэкап"),
    ]


async def configure_bot_menu(
    bot,
    make_command: Callable[[BotMenuCommand], TCommand],
    menu_button,
    log_errors: bool = True,
    timeout_seconds: float = 5.0,
) -> bool:
    commands = [make_command(item) for item in build_bot_commands()]
    try:
        await asyncio.wait_for(bot.set_my_commands(commands), timeout=timeout_seconds)
        await asyncio.wait_for(
            bot.set_chat_menu_button(menu_button=menu_button),
            timeout=timeout_seconds,
        )
    except TimeoutError:
        if log_errors:
            logging.warning("Telegram command menu configuration timed out")
        return False
    except Exception:
        if log_errors:
            logging.exception("Failed to configure Telegram command menu")
        return False
    return True
