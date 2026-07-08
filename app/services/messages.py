from app.models import FinanceStatus
from app.services.finance import MINIMAL_CATEGORIES


HELP_TEXT = """
Команды:
/status - текущий статус
/set_balance 5000 - задать текущий остаток
/add_income 1000 - добавить разовое пополнение к остатку
/set_goal_date 2026-07-05 - дата, до которой нужно дожить
/add_expense 700 еда - записать расход
/edit_last 350 еда - исправить последний расход
/undo - отменить последний расход
/mode - текущий режим бюджета
/set_mode normal - режим: soft, normal или hard
/savings - показать накопления
/set_savings 10000 - задать сумму накоплений
/add_savings 500 - добавить к накоплениям
/backup - сделать резервную копию базы
/report - отчет за сегодня
/today - траты за сегодня
/history - последние расходы
/events - последние действия, которые можно откатить
/week - отчет за последние 7 дней
/month - отчет за текущий месяц
/top - топ категорий за текущий месяц
/categories - список категорий
/export_csv - выгрузить расходы в CSV
/set_reminder 22:30 - поменять время вечернего вопроса

Можно писать обычным текстом:
осталось 5000
пришло 1000
потратил 700 на еду
минус 300
отчет
действия
топ
категории
цель до 5 июля
напоминание 22:30
накопления 10000
сколько можно тратить в день?
история
""".strip()


def rub(amount: int | None) -> str:
    if amount is None:
        return "не задано"
    return f"{amount} ₽"


def format_status(status: FinanceStatus) -> str:
    lines = [
        f"Баланс: {rub(status.balance)}",
        f"Расходы сегодня: {rub(status.spent_today)}",
        f"Режим: {budget_mode_label(status.budget_mode)}",
    ]

    if status.goal_date:
        lines.append(f"Дата цели: {status.goal_date.isoformat()}")
    else:
        lines.append("Дата цели: не задана")

    if status.days_left is not None:
        lines.append(f"Дней до цели: {status.days_left}")
    if status.daily_limit is not None:
        lines.append(f"Безопасный лимит: около {status.daily_limit} ₽/день")
    if status.reserve_amount:
        lines.append(f"Запас режима: {status.reserve_amount} ₽")
    if status.remaining_today is not None:
        lines.append(f"Остаток лимита на сегодня: {status.remaining_today} ₽")

    lines.append(status.forecast)
    return "\n".join(lines)


def format_savings(amount: int) -> str:
    return f"Накопления: {amount} ₽."


def savings_saved(amount: int) -> str:
    return f"Окей, накопления теперь: {amount} ₽."


def savings_added(amount: int, total: int) -> str:
    return f"Отложил {amount} ₽. В накоплениях теперь {total} ₽."


def balance_saved(amount: int, status: FinanceStatus) -> str:
    return f"Окей, зафиксировал остаток: {amount} ₽.\n\n{format_status(status)}"


def income_saved(amount: int, status: FinanceStatus) -> str:
    return (
        f"\u041e\u043a\u0435\u0439, \u0434\u043e\u0431\u0430\u0432\u0438\u043b \u043f\u043e\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435: {amount} \u20bd.\n"
        f"\u0421\u0435\u0439\u0447\u0430\u0441 \u043e\u0441\u0442\u0430\u043b\u043e\u0441\u044c: {rub(status.balance)}.\n"
        f"{status.forecast}"
    )


def income_needs_balance() -> str:
    return "\u0421\u043d\u0430\u0447\u0430\u043b\u0430 \u0437\u0430\u0434\u0430\u0439 \u0442\u0435\u043a\u0443\u0449\u0438\u0439 \u043e\u0441\u0442\u0430\u0442\u043e\u043a: /set_balance 5000"


def expense_saved(amount: int, category: str, status: FinanceStatus) -> str:
    return (
        f"Окей, записал: минус {amount} ₽ на {category}.\n"
        f"Сейчас осталось: {rub(status.balance)}.\n"
        f"Сегодня потрачено: {rub(status.spent_today)}.\n"
        f"{status.forecast}"
    )


def goal_date_saved(goal_date: str, status: FinanceStatus) -> str:
    return f"Принял дату цели: {goal_date}.\n\n{format_status(status)}"


def unknown_text() -> str:
    return (
        "Я не уверен, как это записать. Напиши, например: "
        "\"осталось 5000\", \"потратил 700 на еду\" или \"отчет\"."
    )


def ask_balance() -> str:
    return "Вечерняя сверка: сколько денег осталось сейчас?"


def format_expenses(title: str, expenses: list[dict]) -> str:
    if not expenses:
        return f"{title}\nРасходов пока нет."

    lines = [title]
    total = 0
    for item in expenses:
        amount = int(item["amount"])
        total += amount
        created_at = str(item["created_at"]).replace("T", " ")[:16]
        category = item["category"]
        lines.append(f"{created_at} — {amount} ₽, {category}")

    lines.append(f"Итого: {total} ₽.")
    return "\n".join(lines)


def format_today_report(expenses: list[dict], categories: list[dict]) -> str:
    lines = [format_expenses("\u0420\u0430\u0441\u0445\u043e\u0434\u044b \u0441\u0435\u0433\u043e\u0434\u043d\u044f:", expenses)]
    if categories:
        lines.append("")
        lines.append("\u041f\u043e \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u044f\u043c:")
        for item in categories:
            lines.append(f"{item['category']}: {int(item['total'])} \u20bd")
    return "\n".join(lines)


def format_categories(limit_examples: int = 6) -> str:
    lines = ["Категории и примеры слов:"]
    for category, words in MINIMAL_CATEGORIES.items():
        examples = sorted(word for word in words if word != category)[:limit_examples]
        if examples:
            lines.append(f"{category}: {', '.join(examples)}")
        else:
            lines.append(category)
    return "\n".join(lines)


def format_actions(actions: list[dict]) -> str:
    if not actions:
        return "\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0445 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0439 \u043f\u043e\u043a\u0430 \u043d\u0435\u0442."

    lines = ["\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f:"]
    for action in actions:
        created_at = str(action["created_at"]).replace("T", " ")[:16]
        lines.append(f"{created_at} \u2014 {action_label(action)}")
    lines.append("\u041a\u043e\u043c\u0430\u043d\u0434\u0430 /undo \u043e\u0442\u043a\u0430\u0442\u0438\u0442 \u0441\u0430\u043c\u043e\u0435 \u0432\u0435\u0440\u0445\u043d\u0435\u0435.")
    return "\n".join(lines)


def action_label(action: dict) -> str:
    amount = action.get("amount")
    action_type = action.get("action_type")
    details = action.get("details") or {}
    if action_type == "add_savings":
        return f"\u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f +{amount} \u20bd"
    if action_type == "add_income":
        return f"\u043f\u043e\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 +{amount} \u20bd"
    if action_type == "add_expense":
        category = details.get("category", "\u0440\u0430\u0441\u0445\u043e\u0434")
        return f"\u0440\u0430\u0441\u0445\u043e\u0434 -{amount} \u20bd, {category}"
    if action_type == "edit_expense":
        return "\u043f\u0440\u0430\u0432\u043a\u0430 \u0440\u0430\u0441\u0445\u043e\u0434\u0430"
    if action_type == "set_balance":
        return f"\u0431\u0430\u043b\u0430\u043d\u0441 -> {action.get('new_balance')} \u20bd"
    if action_type == "set_savings":
        return f"\u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f -> {action.get('new_savings')} \u20bd"
    return str(action_type or "\u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0435")


def reminder_saved(reminder_time: str) -> str:
    return f"Окей, вечерний вопрос теперь в {reminder_time}."


def undo_saved(expense: dict) -> str:
    amount = int(expense["amount"])
    category = expense["category"]
    new_balance = expense.get("new_balance")
    if new_balance is None:
        return f"Откатил последний расход: {amount} ₽ на {category}."
    return f"Откатил последний расход: {amount} ₽ на {category}. Сейчас осталось {new_balance} ₽."


def undo_action_saved(action: dict) -> str:
    action_type = action.get("action_type")
    amount = int(action["amount"]) if action.get("amount") is not None else None
    if action_type == "add_income":
        return (
            f"\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043f\u043e\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435: {amount} \u20bd. "
            f"\u041e\u0441\u0442\u0430\u0442\u043e\u043a \u0441\u043d\u043e\u0432\u0430 {action['old_balance']} \u20bd."
        )
    if action_type == "add_savings":
        return (
            f"\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f: {amount} \u20bd. "
            f"\u0412 \u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u044f\u0445 \u0441\u043d\u043e\u0432\u0430 {action['old_savings']} \u20bd."
        )
    if action_type == "set_balance":
        return (
            "\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0435 "
            f"\u0431\u0430\u043b\u0430\u043d\u0441\u0430. \u041e\u0441\u0442\u0430\u0442\u043e\u043a \u0441\u043d\u043e\u0432\u0430 {rub(action.get('old_balance'))}."
        )
    if action_type == "set_savings":
        return (
            "\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0435 "
            f"\u043d\u0430\u043a\u043e\u043f\u043b\u0435\u043d\u0438\u0439. \u0422\u0435\u043f\u0435\u0440\u044c {action['old_savings']} \u20bd."
        )
    if action_type == "add_expense":
        category = (action.get("details") or {}).get("category", "расход")
        balance = action.get("old_balance")
        if balance is None:
            return f"\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u0440\u0430\u0441\u0445\u043e\u0434: {amount} \u20bd \u043d\u0430 {category}."
        return (
            f"\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u0440\u0430\u0441\u0445\u043e\u0434: {amount} \u20bd \u043d\u0430 {category}. "
            f"\u041e\u0441\u0442\u0430\u0442\u043e\u043a \u0441\u043d\u043e\u0432\u0430 {balance} \u20bd."
        )
    if action_type == "edit_expense":
        return "\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043f\u0440\u0430\u0432\u043a\u0443 \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0435\u0433\u043e \u0440\u0430\u0441\u0445\u043e\u0434\u0430."
    if "category" in action:
        return undo_saved(action)
    return "\u041e\u0442\u043a\u0430\u0442\u0438\u043b \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0435\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0435."


def nothing_to_undo() -> str:
    return "Пока нечего отменять: расходов в истории нет."


def edit_last_saved(expense: dict) -> str:
    old_amount = int(expense["old_amount"])
    amount = int(expense["amount"])
    category = expense["category"]
    new_balance = expense.get("new_balance")
    if new_balance is None:
        return (
            f"\u0418\u0441\u043f\u0440\u0430\u0432\u0438\u043b \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u0440\u0430\u0441\u0445\u043e\u0434: "
            f"\u0431\u044b\u043b\u043e {old_amount} \u20bd, \u0441\u0442\u0430\u043b\u043e {amount} \u20bd \u043d\u0430 {category}."
        )
    return (
        f"\u0418\u0441\u043f\u0440\u0430\u0432\u0438\u043b \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u0440\u0430\u0441\u0445\u043e\u0434: "
        f"\u0431\u044b\u043b\u043e {old_amount} \u20bd, \u0441\u0442\u0430\u043b\u043e {amount} \u20bd \u043d\u0430 {category}. "
        f"\u0421\u0435\u0439\u0447\u0430\u0441 \u043e\u0441\u0442\u0430\u043b\u043e\u0441\u044c {new_balance} \u20bd."
    )


def nothing_to_edit() -> str:
    return "\u041f\u043e\u043a\u0430 \u043d\u0435\u0447\u0435\u0433\u043e \u0438\u0441\u043f\u0440\u0430\u0432\u043b\u044f\u0442\u044c: \u0440\u0430\u0441\u0445\u043e\u0434\u043e\u0432 \u0432 \u0438\u0441\u0442\u043e\u0440\u0438\u0438 \u043d\u0435\u0442."


def budget_mode_label(mode: str) -> str:
    labels = {
        "soft": "мягкий",
        "normal": "нормальный",
        "hard": "жесткий",
    }
    return labels.get(mode, "нормальный")


def budget_mode_percent(mode: str) -> int:
    percents = {
        "soft": 100,
        "normal": 90,
        "hard": 80,
    }
    return percents.get(mode, 90)


def format_mode(mode: str, balance: int | None, reserve_amount: int) -> str:
    label = budget_mode_label(mode)
    percent = budget_mode_percent(mode)
    lines = [
        f"Режим: {label}",
        f"Для трат учитываю {percent}% от остатка.",
    ]
    if balance is not None:
        lines.append(f"Баланс: {balance} ₽")
    if reserve_amount:
        lines.append(f"Резерв: {reserve_amount} ₽")
    lines.append("Изменить: /set_mode soft, /set_mode normal или /set_mode hard")
    return "\n".join(lines)


def budget_mode_saved(mode: str) -> str:
    return f"Окей, режим бюджета: {budget_mode_label(mode)}."


def backup_saved(verification) -> str:
    status = "OK" if verification.ok else "ОШИБКА"
    return (
        f"Бэкап базы готов: {verification.path}\n"
        f"Проверка: {status}\n"
        f"integrity_check: {verification.integrity}\n"
        f"Размер: {verification.size_bytes} байт"
    )
