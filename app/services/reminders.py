from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from aiogram import Bot

from app.services.backups import create_sqlite_backup, prune_backups, verify_sqlite_backup
from app.services.messages import ask_balance


def setup_reminders(
    bot: Bot,
    scheduler: AsyncIOScheduler,
    telegram_id: int,
    reminder_time: str,
    timezone: str,
) -> None:
    hour, minute = parse_reminder_time(reminder_time)
    scheduler.add_job(
        send_balance_question,
        CronTrigger(hour=hour, minute=minute, timezone=timezone),
        args=[bot, telegram_id],
        id="daily_balance_question",
        replace_existing=True,
    )


def setup_backups(
    scheduler: AsyncIOScheduler,
    db_path: str,
    backup_dir: str,
    backup_time: str,
    backup_keep: int,
    timezone: str,
) -> None:
    hour, minute = parse_reminder_time(backup_time)
    scheduler.add_job(
        run_backup,
        CronTrigger(hour=hour, minute=minute, timezone=timezone),
        args=[db_path, backup_dir, backup_keep],
        id="daily_sqlite_backup",
        replace_existing=True,
    )


async def send_balance_question(bot: Bot, telegram_id: int) -> None:
    await bot.send_message(telegram_id, ask_balance())


def run_backup(db_path: str, backup_dir: str, backup_keep: int) -> str:
    backup_path = create_sqlite_backup(db_path, backup_dir)
    verification = verify_sqlite_backup(backup_path)
    if not verification.ok:
        raise RuntimeError(
            f"Backup integrity check failed for {backup_path}: {verification.integrity}"
        )
    prune_backups(backup_dir, backup_keep)
    return str(backup_path)


def parse_reminder_time(value: str) -> tuple[int, int]:
    parts = value.strip().split(":")
    if len(parts) != 2:
        raise ValueError("REMINDER_TIME must have HH:MM format")

    hour = int(parts[0])
    minute = int(parts[1])
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise ValueError("REMINDER_TIME must be a valid HH:MM time")
    return hour, minute
