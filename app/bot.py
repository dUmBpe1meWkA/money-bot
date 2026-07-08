import asyncio
import logging
import os
import time

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
from aiogram.types import BotCommand, MenuButtonCommands
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import load_config
from app.database import Database
from app.handlers import commands, text
from app.services.bot_commands import configure_bot_menu
from app.services.reminders import setup_backups, setup_reminders
from app.services.response_rewriter import ResponseRewriter


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    config = load_config()
    os.environ["TZ"] = config.timezone
    if hasattr(time, "tzset"):
        time.tzset()

    db = Database(config.db_path)
    db.init()
    db.ensure_user(config.allowed_user_id, config.reminder_time)
    user = db.get_user(config.allowed_user_id)
    active_reminder_time = user.reminder_time if user and user.reminder_time else config.reminder_time

    session = AiohttpSession(timeout=60)
    bot = Bot(token=config.bot_token, session=session)
    await configure_bot_menu(
        bot,
        make_command=lambda item: BotCommand(
            command=item.command,
            description=item.description,
        ),
        menu_button=MenuButtonCommands(),
    )
    dispatcher = Dispatcher(
        db=db,
        allowed_user_id=config.allowed_user_id,
        reminder_time=active_reminder_time,
        timezone=config.timezone,
        db_path=config.db_path,
        backup_dir=config.backup_dir,
        backup_keep=config.backup_keep,
        response_rewriter=ResponseRewriter(
            enabled=config.response_rewriter_enabled,
            timeout_seconds=config.response_rewriter_timeout,
        ),
    )
    dispatcher.include_router(commands.router)
    dispatcher.include_router(text.router)

    scheduler = AsyncIOScheduler(timezone=config.timezone)
    dispatcher["scheduler"] = scheduler
    setup_reminders(
        bot=bot,
        scheduler=scheduler,
        telegram_id=config.allowed_user_id,
        reminder_time=active_reminder_time,
        timezone=config.timezone,
    )
    setup_backups(
        scheduler=scheduler,
        db_path=config.db_path,
        backup_dir=config.backup_dir,
        backup_time=config.backup_time,
        backup_keep=config.backup_keep,
        timezone=config.timezone,
    )
    scheduler.start()

    while True:
        try:
            await dispatcher.start_polling(bot, polling_timeout=5)
        except TelegramNetworkError as exc:
            logging.warning("Polling network error; retrying in 10 seconds: %s", exc)
            await asyncio.sleep(10)
            continue
        except Exception:
            logging.exception("Polling stopped with error; retrying in 10 seconds")
            await asyncio.sleep(10)
            continue
        break


if __name__ == "__main__":
    asyncio.run(main())
