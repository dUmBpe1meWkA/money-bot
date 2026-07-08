import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class BackupVerification:
    path: Path
    ok: bool
    integrity: str
    size_bytes: int


def create_sqlite_backup(
    db_path: str,
    backups_dir: str,
    now: datetime | None = None,
) -> Path:
    timestamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    target_dir = Path(backups_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    backup_path = target_dir / f"money_bot_{timestamp}.sqlite3"

    source = sqlite3.connect(db_path)
    try:
        destination = sqlite3.connect(backup_path)
        try:
            source.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()

    return backup_path


def verify_sqlite_backup(backup_path: str | Path) -> BackupVerification:
    path = Path(backup_path)
    size_bytes = path.stat().st_size if path.exists() else 0
    if not path.exists() or size_bytes <= 0:
        return BackupVerification(
            path=path,
            ok=False,
            integrity="missing_or_empty",
            size_bytes=size_bytes,
        )

    try:
        conn = sqlite3.connect(path)
        try:
            row = conn.execute("pragma integrity_check").fetchone()
            integrity = str(row[0]) if row else "no_result"
        finally:
            conn.close()
    except sqlite3.DatabaseError as exc:
        integrity = str(exc)

    return BackupVerification(
        path=path,
        ok=integrity == "ok",
        integrity=integrity,
        size_bytes=size_bytes,
    )


def prune_backups(backups_dir: str, keep: int) -> list[Path]:
    if keep <= 0:
        keep = 1

    target_dir = Path(backups_dir)
    if not target_dir.exists():
        return []

    backups = sorted(target_dir.glob("money_bot_*.sqlite3"))
    to_remove = backups[:-keep]
    for path in to_remove:
        path.unlink()
    return to_remove
