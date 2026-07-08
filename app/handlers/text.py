from aiogram import Router
from aiogram.types import Message

from app.database import Database
from app.handlers.commands import deny_if_needed
from app.models import Intent
from app.services.finance import calculate_status
from app.services.keyboards import main_keyboard
from app.services.messages import (
    balance_saved,
    budget_mode_saved,
    edit_last_saved,
    expense_saved,
    format_actions,
    format_categories,
    format_status,
    format_mode,
    format_expenses,
    format_today_report,
    goal_date_saved,
    income_needs_balance,
    income_saved,
    nothing_to_edit,
    nothing_to_undo,
    savings_added,
    savings_saved,
    reminder_saved,
    undo_action_saved,
    unknown_text,
)
from app.services.parser import parse_text
from app.services.reminders import parse_reminder_time, setup_reminders
from app.services.reports import build_monthly_summary, format_top_categories
from app.services.response_rewriter import ResponseRewriter, rewrite_response

router = Router()


@router.message()
async def handle_text(
    message: Message,
    db: Database,
    allowed_user_id: int,
    reminder_time: str,
    scheduler,
    timezone: str,
    response_rewriter: ResponseRewriter,
) -> None:
    if await deny_if_needed(message, allowed_user_id):
        return
    db.ensure_user(allowed_user_id, reminder_time)

    parsed = parse_text(message.text or "")
    if parsed.confidence < 0.7:
        await message.answer(unknown_text(), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.SET_BALANCE and parsed.amount is not None:
        db.set_balance(allowed_user_id, parsed.amount, source="text")
        if parsed.goal_date is not None:
            db.set_goal_date(allowed_user_id, parsed.goal_date)
        status = calculate_status(db, allowed_user_id)
        answer = balance_saved(parsed.amount, status)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "balance_saved",
                answer,
                {"amount": parsed.amount, "balance": status.balance},
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.ADD_INCOME and parsed.amount is not None:
        new_balance = db.add_income(allowed_user_id, parsed.amount)
        if new_balance is None:
            await message.answer(income_needs_balance(), reply_markup=main_keyboard())
            return
        status = calculate_status(db, allowed_user_id)
        answer = income_saved(parsed.amount, status)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "income_saved",
                answer,
                {"amount": parsed.amount, "balance": status.balance},
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.ADD_EXPENSE and parsed.amount is not None:
        category = parsed.category or "прочее"
        db.add_expense(allowed_user_id, parsed.amount, category, parsed.raw_text)
        status = calculate_status(db, allowed_user_id)
        answer = expense_saved(parsed.amount, category, status)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "expense_saved",
                answer,
                {
                    "amount": parsed.amount,
                    "category": category,
                    "balance": status.balance,
                    "spent_today": status.spent_today,
                    "forecast": status.forecast,
                },
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.EDIT_LAST and parsed.amount is not None:
        expense = db.edit_last_expense(
            allowed_user_id,
            parsed.amount,
            parsed.category,
            parsed.raw_text,
        )
        await message.answer(edit_last_saved(expense) if expense else nothing_to_edit(), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.SET_GOAL_DATE and parsed.goal_date is not None:
        db.set_goal_date(allowed_user_id, parsed.goal_date)
        status = calculate_status(db, allowed_user_id)
        answer = goal_date_saved(parsed.goal_date.isoformat(), status)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "goal_date_saved",
                answer,
                {"goal_date": parsed.goal_date.isoformat(), "daily_limit": status.daily_limit},
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent in {Intent.REPORT, Intent.STATUS}:
        await message.answer(format_status(calculate_status(db, allowed_user_id)), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.MODE:
        status = calculate_status(db, allowed_user_id)
        await message.answer(format_mode(status.budget_mode, status.balance, status.reserve_amount), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.TODAY:
        from datetime import date

        today_date = date.today()
        await message.answer(
            format_today_report(
                db.expenses_for_date(allowed_user_id, today_date),
                db.expenses_by_category_today(allowed_user_id, today_date),
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.HISTORY:
        await message.answer(
            format_expenses("Последние расходы:", db.recent_expenses(allowed_user_id, limit=10)),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.ACTIONS:
        await message.answer(format_actions(db.recent_actions(allowed_user_id, limit=10)), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.TOP:
        await message.answer(format_top_categories(build_monthly_summary(db, allowed_user_id)), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.CATEGORIES:
        await message.answer(format_categories(), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.UNDO:
        action = db.undo_last_action(allowed_user_id)
        await message.answer(undo_action_saved(action) if action else nothing_to_undo(), reply_markup=main_keyboard())
        return

    if parsed.intent == Intent.SET_MODE and parsed.value is not None:
        db.set_budget_mode(allowed_user_id, parsed.value)
        status = calculate_status(db, allowed_user_id)
        answer = budget_mode_saved(parsed.value) + "\n\n" + format_status(status)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "budget_mode_saved",
                answer,
                {
                    "mode": parsed.value,
                    "balance": status.balance,
                    "daily_limit": status.daily_limit,
                },
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.SET_REMINDER and parsed.value is not None:
        try:
            parse_reminder_time(parsed.value)
        except ValueError:
            await message.answer(
                "Время нужно в формате HH:MM, например 22:30.",
                reply_markup=main_keyboard(),
            )
            return
        db.set_reminder_time(allowed_user_id, parsed.value)
        setup_reminders(message.bot, scheduler, allowed_user_id, parsed.value, timezone)
        answer = reminder_saved(parsed.value)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "reminder_saved",
                answer,
                {"reminder_time": parsed.value},
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.SET_SAVINGS and parsed.amount is not None:
        db.set_savings_balance(allowed_user_id, parsed.amount)
        answer = savings_saved(parsed.amount)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "savings_saved",
                answer,
                {"amount": parsed.amount},
            ),
            reply_markup=main_keyboard(),
        )
        return

    if parsed.intent == Intent.ADD_SAVINGS and parsed.amount is not None:
        total = db.add_savings(allowed_user_id, parsed.amount)
        answer = savings_added(parsed.amount, total)
        await message.answer(
            await rewrite_response(
                response_rewriter,
                "savings_added",
                answer,
                {"amount": parsed.amount, "total": total},
            ),
            reply_markup=main_keyboard(),
        )
        return

    await message.answer(unknown_text(), reply_markup=main_keyboard())
