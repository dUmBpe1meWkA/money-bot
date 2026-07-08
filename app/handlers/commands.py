from datetime import date
from pathlib import Path

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import FSInputFile
from aiogram.types import Message

from app.database import Database
from app.services.finance import calculate_status, normalize_budget_mode, normalize_category
from app.services.keyboards import main_keyboard
from app.services.messages import (
    HELP_TEXT,
    balance_saved,
    backup_saved,
    budget_mode_saved,
    edit_last_saved,
    expense_saved,
    format_actions,
    format_categories,
    format_expenses,
    format_mode,
    format_status,
    format_today_report,
    goal_date_saved,
    nothing_to_edit,
    nothing_to_undo,
    reminder_saved,
    format_savings,
    savings_added,
    savings_saved,
    income_needs_balance,
    income_saved,
    undo_action_saved,
)
from app.services.reminders import parse_reminder_time, setup_reminders
from app.services.reports import (
    build_csv,
    build_monthly_summary,
    build_weekly_summary,
    format_monthly_summary,
    format_top_categories,
    format_weekly_summary,
)
from app.services.backups import create_sqlite_backup, prune_backups, verify_sqlite_backup

router = Router()


def is_allowed(message: Message, allowed_user_id: int) -> bool:
    return bool(message.from_user and message.from_user.id == allowed_user_id)


async def deny_if_needed(message: Message, allowed_user_id: int) -> bool:
    if is_allowed(message, allowed_user_id):
        return False
    await message.answer("Доступ закрыт.")
    return True


@router.message(Command("start"))
async def start(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(
        "Я буду помогать держать деньги под контролем. Начни с /set_balance 5000 "
        "и /set_goal_date 2026-07-05.\n\n" + HELP_TEXT,
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
async def help_command(message: Message, allowed_user_id: int) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    await message.answer(HELP_TEXT, reply_markup=main_keyboard())


@router.message(Command("status"))
async def status(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_status(calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("report"))
async def report(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_status(calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("today"))
async def today(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    today_date = date.today()
    await message.answer(
        format_today_report(
            db.expenses_for_date(allowed_user_id, today_date),
            db.expenses_by_category_today(allowed_user_id, today_date),
        ),
        reply_markup=main_keyboard(),
    )


@router.message(Command("history"))
async def history(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(
        format_expenses("Последние расходы:", db.recent_expenses(allowed_user_id, limit=10)),
        reply_markup=main_keyboard(),
    )


@router.message(Command("events"))
async def events(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_actions(db.recent_actions(allowed_user_id, limit=10)), reply_markup=main_keyboard())


@router.message(Command("undo"))
async def undo(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    action = db.undo_last_action(allowed_user_id)
    await message.answer(undo_action_saved(action) if action else nothing_to_undo(), reply_markup=main_keyboard())


@router.message(Command("mode"))
async def mode(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    status = calculate_status(db, allowed_user_id)
    await message.answer(format_mode(status.budget_mode, status.balance, status.reserve_amount), reply_markup=main_keyboard())


@router.message(Command("edit_last"))
async def edit_last(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    parsed = parse_amount_category_argument(message.text)
    if parsed is None:
        await message.answer("Напиши так: /edit_last 350 еда", reply_markup=main_keyboard())
        return

    amount, category = parsed
    expense = db.edit_last_expense(allowed_user_id, amount, category, message.text)
    await message.answer(edit_last_saved(expense) if expense else nothing_to_edit(), reply_markup=main_keyboard())


@router.message(Command("set_mode"))
async def set_mode(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Напиши так: /set_mode normal. Варианты: soft, normal, hard.", reply_markup=main_keyboard())
        return

    raw_mode = parts[1].strip().lower()
    mode = normalize_budget_mode(raw_mode)
    if raw_mode not in {"soft", "normal", "hard"}:
        await message.answer("Не понял режим. Варианты: soft, normal, hard.", reply_markup=main_keyboard())
        return

    db.set_budget_mode(allowed_user_id, mode)
    await message.answer(
        budget_mode_saved(mode) + "\n\n" + format_status(calculate_status(db, allowed_user_id)),
        reply_markup=main_keyboard(),
    )


@router.message(Command("savings"))
async def savings(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    user = db.get_user(allowed_user_id)
    await message.answer(format_savings(user.savings_balance if user else 0), reply_markup=main_keyboard())


@router.message(Command("set_savings"))
async def set_savings(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    amount = parse_int_argument(message.text)
    if amount is None:
        await message.answer("Напиши так: /set_savings 10000", reply_markup=main_keyboard())
        return

    db.set_savings_balance(allowed_user_id, amount)
    await message.answer(savings_saved(amount), reply_markup=main_keyboard())


@router.message(Command("add_savings"))
async def add_savings(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    amount = parse_int_argument(message.text)
    if amount is None:
        await message.answer("Напиши так: /add_savings 500", reply_markup=main_keyboard())
        return

    total = db.add_savings(allowed_user_id, amount)
    await message.answer(savings_added(amount, total), reply_markup=main_keyboard())


@router.message(Command("week"))
async def week(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_weekly_summary(build_weekly_summary(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("month"))
async def month(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_monthly_summary(build_monthly_summary(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("top"))
async def top(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)
    await message.answer(format_top_categories(build_monthly_summary(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("categories"))
async def categories(message: Message, allowed_user_id: int) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    await message.answer(format_categories(), reply_markup=main_keyboard())


@router.message(Command("export_csv"))
async def export_csv(message: Message, db: Database, allowed_user_id: int, reminder_time: str) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    csv_path = Path("/tmp") / f"money_bot_expenses_{allowed_user_id}.csv"
    csv_path.write_text(build_csv(db.all_expenses(allowed_user_id)), encoding="utf-8")
    await message.answer_document(FSInputFile(csv_path), caption="Экспорт расходов в CSV.")


@router.message(Command("backup"))
async def backup(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
    db_path: str,
    backup_dir: str,
    backup_keep: int,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    backup_path = create_sqlite_backup(db_path, backup_dir)
    verification = verify_sqlite_backup(backup_path)
    prune_backups(backup_dir, backup_keep)
    await message.answer(backup_saved(verification), reply_markup=main_keyboard())


@router.message(Command("set_balance"))
async def set_balance(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    amount = parse_int_argument(message.text)
    if amount is None:
        await message.answer("Напиши так: /set_balance 5000", reply_markup=main_keyboard())
        return

    db.set_balance(allowed_user_id, amount)
    await message.answer(balance_saved(amount, calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("add_income"))
async def add_income(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    amount = parse_int_argument(message.text)
    if amount is None:
        await message.answer("Напиши так: /add_income 1000", reply_markup=main_keyboard())
        return

    new_balance = db.add_income(allowed_user_id, amount)
    if new_balance is None:
        await message.answer(income_needs_balance(), reply_markup=main_keyboard())
        return
    await message.answer(income_saved(amount, calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("set_goal_date"))
async def set_goal_date(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    goal_date = parse_date_argument(message.text)
    if goal_date is None:
        await message.answer("Напиши дату так: /set_goal_date 2026-07-05", reply_markup=main_keyboard())
        return

    db.set_goal_date(allowed_user_id, goal_date)
    await message.answer(goal_date_saved(goal_date.isoformat(), calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("add_expense"))
async def add_expense(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Напиши так: /add_expense 700 еда", reply_markup=main_keyboard())
        return

    amount = int(parts[1])
    category = normalize_category(parts[2] if len(parts) > 2 else None)
    db.add_expense(allowed_user_id, amount, category, message.text)
    await message.answer(expense_saved(amount, category, calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())


@router.message(Command("set_reminder"))
async def set_reminder(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
    scheduler,
    timezone: str,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Напиши так: /set_reminder 22:30", reply_markup=main_keyboard())
        return

    try:
        parse_reminder_time(parts[1])
    except ValueError:
        await message.answer("Время нужно в формате HH:MM, например /set_reminder 22:30", reply_markup=main_keyboard())
        return

    db.set_reminder_time(allowed_user_id, parts[1])
    setup_reminders(message.bot, scheduler, allowed_user_id, parts[1], timezone)
    await message.answer(reminder_saved(parts[1]), reply_markup=main_keyboard())


def parse_int_argument(text: str | None) -> int | None:
    if not text:
        return None
    parts = text.split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        return None
    return int(parts[1])


def parse_amount_category_argument(text: str | None) -> tuple[int, str | None] | None:
    if not text:
        return None
    parts = text.split(maxsplit=2)
    if len(parts) < 2 or not parts[1].isdigit():
        return None
    category = normalize_category(parts[2]) if len(parts) > 2 else None
    return int(parts[1]), category


def parse_date_argument(text: str | None) -> date | None:
    if not text:
        return None
    parts = text.split(maxsplit=1)
    if len(parts) != 2:
        return None
    try:
        return date.fromisoformat(parts[1])
    except ValueError:
        return None
