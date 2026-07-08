import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    bot_token: str
    allowed_user_id: int
    db_path: str
    timezone: str
    reminder_time: str
    backup_dir: str
    backup_time: str
    backup_keep: int
    response_rewriter_enabled: bool
    response_rewriter_timeout: float


def load_config() -> Config:
    load_dotenv()

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    allowed_user_id = os.getenv("ALLOWED_USER_ID", "").strip()

    if not bot_token:
        raise RuntimeError("BOT_TOKEN is required")
    if not allowed_user_id.isdigit():
        raise RuntimeError("ALLOWED_USER_ID must be an integer Telegram user id")

    db_path = os.getenv("DB_PATH", "/app/data/money_bot.sqlite3").strip()
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    backup_dir = os.getenv("BACKUP_DIR", "/app/backups").strip()
    Path(backup_dir).mkdir(parents=True, exist_ok=True)

    return Config(
        bot_token=bot_token,
        allowed_user_id=int(allowed_user_id),
        db_path=db_path,
        timezone=os.getenv("TIMEZONE", "Europe/Moscow").strip(),
        reminder_time=os.getenv("REMINDER_TIME", "23:00").strip(),
        backup_dir=backup_dir,
        backup_time=os.getenv("BACKUP_TIME", "03:30").strip(),
        backup_keep=int(os.getenv("BACKUP_KEEP", "14").strip()),
        response_rewriter_enabled=os.getenv("RESPONSE_REWRITER_ENABLED", "false").strip().lower()
        in {"1", "true", "yes", "on"},
        response_rewriter_timeout=float(os.getenv("RESPONSE_REWRITER_TIMEOUT", "1.5").strip()),
    )
