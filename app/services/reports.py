import csv
import io
from dataclasses import dataclass
from datetime import date, timedelta

from app.database import Database


@dataclass(frozen=True)
class WeeklySummary:
    start_date: date
    end_date: date
    total: int
    daily_average: int
    by_category: list[tuple[str, int]]


def build_weekly_summary(
    db: Database,
    telegram_id: int,
    today: date | None = None,
) -> WeeklySummary:
    end_date = today or date.today()
    start_date = end_date - timedelta(days=6)
    expenses = db.expenses_between(telegram_id, start_date, end_date)

    total = sum(int(item["amount"]) for item in expenses)
    categories: dict[str, int] = {}
    for item in expenses:
        category = str(item["category"])
        categories[category] = categories.get(category, 0) + int(item["amount"])

    by_category = sorted(categories.items(), key=lambda item: item[1], reverse=True)
    return WeeklySummary(
        start_date=start_date,
        end_date=end_date,
        total=total,
        daily_average=round(total / 7),
        by_category=by_category,
    )


def build_monthly_summary(
    db: Database,
    telegram_id: int,
    today: date | None = None,
) -> WeeklySummary:
    end_date = today or date.today()
    start_date = end_date.replace(day=1)
    expenses = db.expenses_between(telegram_id, start_date, end_date)

    total = sum(int(item["amount"]) for item in expenses)
    categories: dict[str, int] = {}
    for item in expenses:
        category = str(item["category"])
        categories[category] = categories.get(category, 0) + int(item["amount"])

    days_count = (end_date - start_date).days + 1
    by_category = sorted(categories.items(), key=lambda item: item[1], reverse=True)
    return WeeklySummary(
        start_date=start_date,
        end_date=end_date,
        total=total,
        daily_average=round(total / days_count),
        by_category=by_category,
    )


def format_weekly_summary(summary: WeeklySummary) -> str:
    lines = [
        f"Неделя: {summary.start_date.isoformat()} — {summary.end_date.isoformat()}",
        f"Всего потрачено: {summary.total} ₽",
        f"Среднее в день: около {summary.daily_average} ₽",
    ]

    if summary.by_category:
        lines.append("По категориям:")
        for category, amount in summary.by_category:
            lines.append(f"{category}: {amount} ₽")
    else:
        lines.append("Расходов за неделю пока нет.")

    return "\n".join(lines)


def format_monthly_summary(summary: WeeklySummary) -> str:
    lines = [
        f"Месяц: {summary.start_date.isoformat()} — {summary.end_date.isoformat()}",
        f"Всего потрачено: {summary.total} ₽",
        f"Среднее в день: около {summary.daily_average} ₽",
    ]

    if summary.by_category:
        lines.append("По категориям:")
        for category, amount in summary.by_category:
            lines.append(f"{category}: {amount} ₽")
    else:
        lines.append("Расходов за месяц пока нет.")

    return "\n".join(lines)


def format_top_categories(summary: WeeklySummary, limit: int = 5) -> str:
    lines = [
        f"\u0422\u043e\u043f \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0439: {summary.start_date.isoformat()} \u2014 {summary.end_date.isoformat()}",
        f"\u0412\u0441\u0435\u0433\u043e: {summary.total} \u20bd",
    ]

    if not summary.by_category:
        lines.append("\u0420\u0430\u0441\u0445\u043e\u0434\u043e\u0432 \u0437\u0430 \u043f\u0435\u0440\u0438\u043e\u0434 \u043f\u043e\u043a\u0430 \u043d\u0435\u0442.")
        return "\n".join(lines)

    for category, amount in summary.by_category[:limit]:
        percent = round(amount * 100 / summary.total) if summary.total else 0
        lines.append(f"{category}: {amount} \u20bd ({percent}%)")
    return "\n".join(lines)


def build_csv(expenses: list[dict]) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=["created_at", "amount", "category", "comment"],
        extrasaction="ignore",
    )
    writer.writeheader()
    for item in expenses:
        writer.writerow(
            {
                "created_at": item.get("created_at", ""),
                "amount": item.get("amount", ""),
                "category": item.get("category", ""),
                "comment": item.get("comment", "") or "",
            }
        )
    return output.getvalue()
