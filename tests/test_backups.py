from datetime import datetime
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from app.database import Database
from app.services.backups import create_sqlite_backup, prune_backups, verify_sqlite_backup


class BackupsTest(unittest.TestCase):
    def test_create_sqlite_backup_creates_readable_database_copy(self) -> None:
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "money.sqlite3"
            backups_dir = Path(tmp) / "backups"
            db = Database(str(db_path))
            db.init()
            db.ensure_user(123, "23:00")
            db.set_balance(123, 5000)

            backup_path = create_sqlite_backup(
                str(db_path),
                str(backups_dir),
                now=datetime(2026, 6, 25, 23, 0, 0),
            )

            conn = sqlite3.connect(backup_path)
            try:
                balance = conn.execute(
                    "select current_balance from users where telegram_id = 123"
                ).fetchone()[0]
            finally:
                conn.close()

        self.assertEqual(balance, 5000)
        self.assertTrue(str(backup_path).endswith("money_bot_20260625_230000.sqlite3"))

    def test_prune_backups_keeps_newest_files(self) -> None:
        with TemporaryDirectory() as tmp:
            backups_dir = Path(tmp)
            old = backups_dir / "money_bot_20260620_230000.sqlite3"
            middle = backups_dir / "money_bot_20260621_230000.sqlite3"
            newest = backups_dir / "money_bot_20260622_230000.sqlite3"
            for path in [old, middle, newest]:
                path.write_text("x", encoding="utf-8")

            removed = prune_backups(str(backups_dir), keep=2)

            self.assertEqual([path.name for path in removed], [old.name])
            self.assertFalse(old.exists())
            self.assertTrue(middle.exists())
            self.assertTrue(newest.exists())

    def test_verify_sqlite_backup_checks_integrity(self) -> None:
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "money.sqlite3"
            backups_dir = Path(tmp) / "backups"
            db = Database(str(db_path))
            db.init()
            db.ensure_user(123, "23:00")
            backup_path = create_sqlite_backup(
                str(db_path),
                str(backups_dir),
                now=datetime(2026, 6, 25, 23, 0, 0),
            )

            result = verify_sqlite_backup(backup_path)

        self.assertTrue(result.ok)
        self.assertEqual(result.integrity, "ok")
        self.assertGreater(result.size_bytes, 0)

    def test_verify_sqlite_backup_reports_broken_file(self) -> None:
        with TemporaryDirectory() as tmp:
            backup_path = Path(tmp) / "money_bot_broken.sqlite3"
            backup_path.write_text("not a sqlite database", encoding="utf-8")

            result = verify_sqlite_backup(backup_path)

        self.assertFalse(result.ok)
        self.assertNotEqual(result.integrity, "ok")


if __name__ == "__main__":
    unittest.main()
