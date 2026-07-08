from datetime import date

from app.database import Database
from app.models import FinanceStatus


DEFAULT_CATEGORY = "прочее"
DEFAULT_BUDGET_MODE = "normal"
BUDGET_MODES = {
    "soft": 1.0,
    "normal": 0.9,
    "hard": 0.8,
}
MINIMAL_CATEGORIES = {
    "еда": {
        "еда",
        "еду",
        "обед",
        "ужин",
        "завтрак",
        "кафе",
        "кофе",
        "ресторан",
        "столовая",
        "шаурма",
        "пицца",
        "суши",
    },
    "продукты": {
        "продукты",
        "продукт",
        "магазин",
        "пятерочка",
        "пятёрочка",
        "перекресток",
        "перекрёсток",
        "магнит",
        "дикси",
        "ашан",
        "лента",
        "самокат",
        "вкусвилл",
    },
    "транспорт": {
        "транспорт",
        "такси",
        "метро",
        "автобус",
        "проезд",
        "маршрутка",
        "электричка",
        "каршеринг",
        "бензин",
        "заправка",
        "парковка",
    },
    "дом": {
        "дом",
        "квартира",
        "аренда",
        "жкх",
        "коммуналка",
        "электричество",
        "вода",
        "уборка",
        "быт",
        "хозтовары",
    },
    "здоровье": {
        "здоровье",
        "аптека",
        "лекарства",
        "врач",
        "доктор",
        "клиника",
        "анализы",
        "стоматолог",
    },
    "связь": {
        "связь",
        "телефон",
        "интернет",
        "мобильная",
        "мобилка",
        "симка",
        "тариф",
    },
    "подписки": {
        "подписки",
        "подписка",
        "netflix",
        "spotify",
        "youtube",
        "яндекс",
        "плюс",
        "icloud",
        "telegram",
        "vpn",
    },
    "одежда": {
        "одежда",
        "обувь",
        "кроссовки",
        "футболка",
        "штаны",
        "куртка",
        "магазин одежды",
    },
    "развлечения": {"развлечения", "кино", "игры", "бар", "концерт", "театр", "клуб"},
    "прочее": {"прочее", "другое"},
}


def normalize_category(value: str | None) -> str:
    if not value:
        return DEFAULT_CATEGORY
    lowered = value.lower().strip()
    for category, words in MINIMAL_CATEGORIES.items():
        if lowered == category or lowered in words:
            return category
    return DEFAULT_CATEGORY


def normalize_budget_mode(value: str | None) -> str:
    if value in BUDGET_MODES:
        return value
    return DEFAULT_BUDGET_MODE


def calculate_status(db: Database, telegram_id: int, today: date | None = None) -> FinanceStatus:
    today = today or date.today()
    user = db.get_user(telegram_id)
    if user is None:
        raise ValueError("User does not exist")

    spent_today = db.today_expenses_sum(telegram_id, today)
    days_left = None
    daily_limit = None
    remaining_today = None
    budget_mode = normalize_budget_mode(user.budget_mode)
    reserve_amount = 0

    if user.goal_date is not None:
        days_left = max((user.goal_date - today).days + 1, 0)

    if user.current_balance is not None and days_left:
        spendable_balance = int(user.current_balance * BUDGET_MODES[budget_mode])
        reserve_amount = user.current_balance - spendable_balance
        daily_limit = spendable_balance // days_left
        remaining_today = daily_limit - spent_today

    forecast = build_forecast(user.current_balance, days_left, daily_limit, spent_today)
    return FinanceStatus(
        balance=user.current_balance,
        goal_date=user.goal_date,
        days_left=days_left,
        daily_limit=daily_limit,
        spent_today=spent_today,
        remaining_today=remaining_today,
        budget_mode=budget_mode,
        reserve_amount=reserve_amount,
        forecast=forecast,
    )


def build_forecast(
    balance: int | None,
    days_left: int | None,
    daily_limit: int | None,
    spent_today: int,
) -> str:
    if balance is None:
        return "Сначала задай текущий остаток."
    if days_left is None:
        return "Задай дату цели, и я посчитаю дневной лимит."
    if days_left <= 0:
        return "Дата цели уже наступила или прошла. Лучше обновить цель."
    if daily_limit is None:
        return "Пока не хватает данных для прогноза."
    if daily_limit <= 0:
        return "Денег до цели не хватает даже на минимальный дневной лимит."
    if spent_today > daily_limit:
        over = spent_today - daily_limit
        return f"Сегодня перебор примерно на {over} ₽. Дальше лучше сбавить темп."
    economy = daily_limit - spent_today
    return f"Сегодня в рамках лимита. Запас на день примерно {economy} ₽."
