from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum


class Intent(str, Enum):
    SET_BALANCE = "set_balance"
    ADD_INCOME = "add_income"
    ADD_EXPENSE = "add_expense"
    REPORT = "report"
    TODAY = "today"
    HISTORY = "history"
    ACTIONS = "actions"
    TOP = "top"
    CATEGORIES = "categories"
    UNDO = "undo"
    EDIT_LAST = "edit_last"
    SET_MODE = "set_mode"
    MODE = "mode"
    ADD_SAVINGS = "add_savings"
    SET_SAVINGS = "set_savings"
    SAVINGS = "savings"
    SET_REMINDER = "set_reminder"
    STATUS = "status"
    SET_GOAL_DATE = "set_goal_date"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class User:
    telegram_id: int
    created_at: datetime
    current_balance: int | None
    goal_date: date | None
    reminder_time: str | None
    budget_mode: str = "normal"
    savings_balance: int = 0


@dataclass(frozen=True)
class ParsedMessage:
    intent: Intent
    amount: int | None = None
    category: str | None = None
    goal_date: date | None = None
    value: str | None = None
    confidence: float = 0.0
    raw_text: str = ""


@dataclass(frozen=True)
class FinanceStatus:
    balance: int | None
    goal_date: date | None
    days_left: int | None
    daily_limit: int | None
    spent_today: int
    remaining_today: int | None
    forecast: str
    budget_mode: str = "normal"
    reserve_amount: int = 0
