import re
from datetime import date, timedelta

from app.models import Intent, ParsedMessage
from app.services.finance import normalize_category


WEEKDAYS = {
    "понедельника": 0,
    "вторника": 1,
    "среды": 2,
    "четверга": 3,
    "пятницы": 4,
    "субботы": 5,
    "воскресенья": 6,
}

MONTHS = {
    "января": 1,
    "январь": 1,
    "февраля": 2,
    "февраль": 2,
    "марта": 3,
    "март": 3,
    "апреля": 4,
    "апрель": 4,
    "мая": 5,
    "май": 5,
    "июня": 6,
    "июнь": 6,
    "июля": 7,
    "июль": 7,
    "августа": 8,
    "август": 8,
    "сентября": 9,
    "сентябрь": 9,
    "октября": 10,
    "октябрь": 10,
    "ноября": 11,
    "ноябрь": 11,
    "декабря": 12,
    "декабрь": 12,
}


def parse_text(text: str, today: date | None = None) -> ParsedMessage:
    today = today or date.today()
    raw = text.strip()
    normalized = raw.lower().replace(",", ".")

    if not normalized:
        return ParsedMessage(intent=Intent.UNKNOWN, raw_text=raw)

    if normalized in {"отмени", "отмена", "undo", "откат", "откати"}:
        return ParsedMessage(intent=Intent.UNDO, confidence=0.95, raw_text=raw)

    budget_mode = extract_budget_mode(normalized)
    if budget_mode is not None:
        return ParsedMessage(
            intent=Intent.SET_MODE,
            value=budget_mode,
            confidence=0.95,
            raw_text=raw,
        )

    if normalized in {"\u0440\u0435\u0436\u0438\u043c", "mode", "\u0440\u0435\u0436\u0438\u043c \u0431\u044e\u0434\u0436\u0435\u0442\u0430"}:
        return ParsedMessage(intent=Intent.MODE, confidence=0.95, raw_text=raw)

    if any(word in normalized for word in ("отчет", "отчёт")):
        return ParsedMessage(intent=Intent.REPORT, confidence=0.95, raw_text=raw)

    if any(word in normalized for word in ("история", "последние траты", "последние расходы")):
        return ParsedMessage(intent=Intent.HISTORY, confidence=0.95, raw_text=raw)

    if normalized in {
        "\u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
        "\u0438\u0441\u0442\u043e\u0440\u0438\u044f \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0439",
        "events",
    }:
        return ParsedMessage(intent=Intent.ACTIONS, confidence=0.95, raw_text=raw)

    if normalized in {
        "\u0442\u043e\u043f",
        "\u0442\u043e\u043f \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0439",
        "\u0433\u043b\u0430\u0432\u043d\u044b\u0435 \u0442\u0440\u0430\u0442\u044b",
        "top",
    }:
        return ParsedMessage(intent=Intent.TOP, confidence=0.95, raw_text=raw)

    if normalized in {
        "\u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
        "\u0441\u043f\u0438\u0441\u043e\u043a \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0439",
        "\u043a\u0430\u043a\u0438\u0435 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
        "categories",
    }:
        return ParsedMessage(intent=Intent.CATEGORIES, confidence=0.95, raw_text=raw)

    if normalized in {"сегодня", "траты сегодня", "расходы сегодня"}:
        return ParsedMessage(intent=Intent.TODAY, confidence=0.95, raw_text=raw)

    if "сколько" in normalized and ("тратить" in normalized or "лимит" in normalized):
        return ParsedMessage(intent=Intent.STATUS, confidence=0.9, raw_text=raw)

    reminder_time = extract_reminder_time(normalized)
    if reminder_time is not None and is_reminder_text(normalized):
        return ParsedMessage(
            intent=Intent.SET_REMINDER,
            value=reminder_time,
            confidence=0.9,
            raw_text=raw,
        )

    amount = extract_amount(normalized)
    goal_date = extract_goal_date(normalized, today)

    if amount is not None and is_edit_last_text(normalized):
        category = extract_category(normalized)
        if not has_known_category(normalized):
            category = None
        return ParsedMessage(
            intent=Intent.EDIT_LAST,
            amount=amount,
            category=category,
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and is_income_text(normalized):
        return ParsedMessage(
            intent=Intent.ADD_INCOME,
            amount=amount,
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and is_set_savings_text(normalized):
        return ParsedMessage(
            intent=Intent.SET_SAVINGS,
            amount=amount,
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and is_add_savings_text(normalized):
        return ParsedMessage(
            intent=Intent.ADD_SAVINGS,
            amount=amount,
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and is_balance_text(normalized):
        return ParsedMessage(
            intent=Intent.SET_BALANCE,
            amount=amount,
            goal_date=goal_date,
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and is_expense_text(normalized):
        return ParsedMessage(
            intent=Intent.ADD_EXPENSE,
            amount=amount,
            category=extract_category(normalized),
            confidence=0.9,
            raw_text=raw,
        )

    if amount is not None and re.search(r"\bна\s+[а-яёa-z]+", normalized):
        return ParsedMessage(
            intent=Intent.ADD_EXPENSE,
            amount=amount,
            category=extract_category(normalized),
            confidence=0.75,
            raw_text=raw,
        )

    if amount is not None and has_known_category(normalized):
        return ParsedMessage(
            intent=Intent.ADD_EXPENSE,
            amount=amount,
            category=extract_category(normalized),
            confidence=0.75,
            raw_text=raw,
        )

    if goal_date is not None:
        return ParsedMessage(
            intent=Intent.SET_GOAL_DATE,
            goal_date=goal_date,
            confidence=0.75,
            raw_text=raw,
        )

    return ParsedMessage(intent=Intent.UNKNOWN, raw_text=raw)


def is_balance_text(text: str) -> bool:
    markers = ("осталось", "остаток", "сейчас", "у меня", "на руках")
    expense_markers = ("потрат", "минус", "слил", "купил", "ушло")
    return any(marker in text for marker in markers) and not any(
        marker in text for marker in expense_markers
    )


def is_expense_text(text: str) -> bool:
    return any(
        marker in text
        for marker in ("потрат", "минус", "слил", "купил", "ушло", "сняли", "списали")
    )


def is_set_savings_text(text: str) -> bool:
    return (
        text.startswith("накопления")
        or text.startswith("накоплено")
        or text.startswith("сбережения")
        or "в накоплениях" in text
    )


def is_add_savings_text(text: str) -> bool:
    return any(
        marker in text
        for marker in ("отложил", "отложила", "накопил", "в копилку", "добавь в накопления")
    )


def is_reminder_text(text: str) -> bool:
    return any(
        marker in text
        for marker in (
            "напомин",
            "вечерний вопрос",
            "спрашивай",
            "спроси",
            "пиши",
        )
    )


def is_income_text(text: str) -> bool:
    return any(
        marker in text
        for marker in (
            "\u043f\u0440\u0438\u0448\u043b",
            "\u0437\u0430\u0447\u0438\u0441\u043b",
            "\u043f\u043e\u043f\u043e\u043b\u043d",
            "\u0434\u043e\u0445\u043e\u0434",
            "\u043f\u0435\u0440\u0435\u0432\u0435\u043b\u0438",
            "\u043f\u0435\u0440\u0435\u0432\u043e\u0434",
        )
    )


def is_edit_last_text(text: str) -> bool:
    if "last" in text:
        return True
    if "\u043f\u043e\u0441\u043b\u0435\u0434\u043d" not in text:
        return False
    return any(
        marker in text
        for marker in (
            "\u0438\u0441\u043f\u0440\u0430\u0432",
            "\u043f\u043e\u043f\u0440\u0430\u0432",
            "\u0438\u0437\u043c\u0435\u043d",
            "\u0437\u0430\u043c\u0435\u043d",
            "\u043f\u043e\u0441\u043b\u0435\u0434\u043d",
        )
    )


def extract_amount(text: str) -> int | None:
    if "полторы тысячи" in text or "полтора тысячи" in text:
        return 1500
    if "тысяча" in text and not re.search(r"\d", text):
        return 1000

    match = re.search(r"(\d+(?:[.\s]\d+)?)\s*([кk])?\b", text)
    if not match:
        return None

    number_text = match.group(1).replace(" ", "")
    try:
        value = float(number_text)
    except ValueError:
        return None

    suffix = match.group(2)
    if suffix:
        value *= 1000

    return int(round(value))


def extract_category(text: str) -> str:
    match = re.search(r"\b(?:на|за)\s+([а-яёa-z]+)", text)
    if match:
        return normalize_category(match.group(1))

    for word in re.findall(r"[а-яёa-z]+", text):
        category = normalize_category(word)
        if category != "прочее":
            return category

    return "прочее"


def has_known_category(text: str) -> bool:
    return extract_category(text) != "прочее"


def extract_budget_mode(text: str) -> str | None:
    if "режим" not in text:
        return None
    if "мяг" in text or "soft" in text:
        return "soft"
    if "жест" in text or "жёст" in text or "hard" in text:
        return "hard"
    if "норм" in text or "normal" in text:
        return "normal"
    return None


def extract_reminder_time(text: str) -> str | None:
    match = re.search(r"\b([01]?\d|2[0-3])[:.](\d{2})\b", text)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2))
    if not 0 <= minute <= 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def extract_goal_date(text: str, today: date) -> date | None:
    match = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    if match:
        try:
            return date.fromisoformat(match.group(1))
        except ValueError:
            return None

    match = re.search(r"(\d{1,2})[.](\d{1,2})(?:[.](\d{4}))?", text)
    if match:
        day = int(match.group(1))
        month = int(match.group(2))
        year = int(match.group(3) or today.year)
        try:
            parsed = date(year, month, day)
        except ValueError:
            return None
        if parsed < today and match.group(3) is None:
            parsed = date(today.year + 1, month, day)
        return parsed

    month_names = "|".join(MONTHS)
    match = re.search(rf"\b(\d{{1,2}})\s+({month_names})(?:\s+(\d{{4}}))?\b", text)
    if match:
        day = int(match.group(1))
        month = MONTHS[match.group(2)]
        year = int(match.group(3) or today.year)
        try:
            parsed = date(year, month, day)
        except ValueError:
            return None
        if parsed < today and match.group(3) is None:
            parsed = date(today.year + 1, month, day)
        return parsed

    for word, weekday in WEEKDAYS.items():
        if f"до {word}" in text:
            delta = (weekday - today.weekday()) % 7
            if delta == 0:
                delta = 7
            return today + timedelta(days=delta)

    return None
