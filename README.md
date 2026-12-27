# Money Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Personal Telegram bot for tracking cash balance, expenses, savings, reports, and daily spending limits.

The bot is intentionally simple: deterministic command and text parsing are the primary interface, and financial state is stored locally in SQLite.

Portfolio: [portfolio.lu3x.space](https://portfolio.lu3x.space/)

## Features

* Single-user access by Telegram user ID
* SQLite storage in a local `data/` directory
* Docker Compose deployment with no public inbound ports
* Balance, income, expense, savings, and daily-limit tracking
* Budget modes: `soft`, `normal`, `hard`
* Natural text parser for common Russian spending phrases
* Reports: today, history, weekly summary, monthly summary, top categories
* CSV export
* Undo and edit-last-expense flows
* Scheduled reminders
* Manual and scheduled backups
* Unit tests for parser, finance logic, database operations, messages, reports, backups, and bot commands

## Stack

* Python
* aiogram
* APScheduler
* SQLite
* Docker / Docker Compose
* unittest

## Repository Structure

```text
app/
  bot.py                 Application entrypoint
  config.py              Environment-based configuration
  database.py            SQLite access layer
  handlers/              Telegram command and text handlers
  migrations/            SQLite schema
  services/              Finance, parser, reports, backups, messages
tests/                   Unit tests
Dockerfile               Runtime image
docker-compose.yml       Local deployment
config.sample            Safe public configuration template
```

## Configuration

Create a private `.env` file from the safe public sample:

```bash
cp config.sample .env
```

Then set:

```env
BOT_TOKEN=replace-with-telegram-bot-token
ALLOWED_USER_ID=123456789
DB_PATH=/app/data/money_bot.sqlite3
TIMEZONE=Europe/Moscow
REMINDER_TIME=23:00
BACKUP_DIR=/app/backups
BACKUP_TIME=03:30
BACKUP_KEEP=14
RESPONSE_REWRITER_ENABLED=false
RESPONSE_REWRITER_TIMEOUT=1.5
```

`BOT_TOKEN` is created through BotFather. `ALLOWED_USER_ID` is your Telegram user ID.

Do not commit `.env`, SQLite databases, backups, or VPN configuration files.

## Run With Docker

```bash
docker compose up -d --build
```

Logs:

```bash
docker logs -f money-bot
```

Stop:

```bash
docker compose down
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Main Bot Commands

```text
/start
/help
/status
/set_balance 5000
/add_income 1000
/set_goal_date 2026-07-05
/add_expense 700 food
/edit_last 350 food
/undo
/mode
/set_mode hard
/set_savings 10000
/add_savings 500
/savings
/backup
/report
/today
/history
/events
/week
/month
/top
/categories
/export_csv
/set_reminder 22:30
```

The text parser is optimized for Russian personal-finance phrases, for example:

```text
осталось 4300
пришло 1000
потратил 450 на продукты
минус 300
отчет
история
топ
категории
кофе 250
сняли 300 за такси
исправь последний на 350
отмени
режим жесткий
отложил 500
накопления 10000
цель до 5 июля
напоминание 22:30
```

## Deployment Notes

The default `docker-compose.yml` runs as a standalone bot container and does not expose ports.

If Telegram access must be routed through an existing VPN container, set Docker networking explicitly in your private deployment override instead of committing production-specific settings to this repository.

## LLM Response Rewriter

The deterministic parser remains the source of truth. The optional response rewriter can only rephrase already prepared responses and is disabled by default.

It must not make financial decisions or mutate financial state.

## License

MIT. See [LICENSE](LICENSE).
