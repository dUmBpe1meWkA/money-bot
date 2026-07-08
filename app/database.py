import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from collections.abc import Iterator
from typing import Any

from app.models import User


def now_iso() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init(self) -> None:
        migration_path = Path(__file__).parent / "migrations" / "001_init.sql"
        with self.session() as conn:
            conn.executescript(migration_path.read_text(encoding="utf-8"))
            self.ensure_columns(conn)

    def ensure_columns(self, conn: sqlite3.Connection) -> None:
        user_columns = {
            row["name"] for row in conn.execute("pragma table_info(users)").fetchall()
        }
        if "budget_mode" not in user_columns:
            conn.execute(
                "alter table users add column budget_mode text not null default 'normal'"
            )
        if "savings_balance" not in user_columns:
            conn.execute(
                "alter table users add column savings_balance integer not null default 0"
            )
        conn.execute(
            """
            create table if not exists action_log (
                id integer primary key autoincrement,
                telegram_id integer not null,
                action_type text not null,
                entity_id integer,
                amount integer,
                old_balance integer,
                new_balance integer,
                old_savings integer,
                new_savings integer,
                details text,
                created_at text not null
            )
            """
        )

    def insert_action(
        self,
        conn: sqlite3.Connection,
        telegram_id: int,
        action_type: str,
        *,
        entity_id: int | None = None,
        amount: int | None = None,
        old_balance: int | None = None,
        new_balance: int | None = None,
        old_savings: int | None = None,
        new_savings: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        conn.execute(
            """
            insert into action_log (
                telegram_id, action_type, entity_id, amount, old_balance,
                new_balance, old_savings, new_savings, details, created_at
            )
            values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                telegram_id,
                action_type,
                entity_id,
                amount,
                old_balance,
                new_balance,
                old_savings,
                new_savings,
                json.dumps(details or {}, ensure_ascii=False),
                now_iso(),
            ),
        )

    def ensure_user(self, telegram_id: int, reminder_time: str) -> None:
        with self.session() as conn:
            conn.execute(
                """
                insert into users (telegram_id, created_at, reminder_time)
                values (?, ?, ?)
                on conflict(telegram_id) do nothing
                """,
                (telegram_id, now_iso(), reminder_time),
            )

    def get_user(self, telegram_id: int) -> User | None:
        with self.session() as conn:
            row = conn.execute(
                "select * from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()

        if row is None:
            return None

        goal_date = date.fromisoformat(row["goal_date"]) if row["goal_date"] else None
        return User(
            telegram_id=row["telegram_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            current_balance=row["current_balance"],
            goal_date=goal_date,
            reminder_time=row["reminder_time"],
            budget_mode=row["budget_mode"] or "normal",
            savings_balance=int(row["savings_balance"] or 0),
        )

    def set_balance(self, telegram_id: int, amount: int, source: str = "manual") -> None:
        with self.session() as conn:
            row = conn.execute(
                "select current_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            old_balance = row["current_balance"] if row is not None else None
            conn.execute(
                "update users set current_balance = ? where telegram_id = ?",
                (amount, telegram_id),
            )
            conn.execute(
                """
                insert into balance_events (telegram_id, amount, source, created_at)
                values (?, ?, ?, ?)
                """,
                (telegram_id, amount, source, now_iso()),
            )
            self.insert_action(
                conn,
                telegram_id,
                "set_balance",
                amount=amount,
                old_balance=old_balance,
                new_balance=amount,
                details={"source": source},
            )

    def add_income(self, telegram_id: int, amount: int) -> int | None:
        with self.session() as conn:
            row = conn.execute(
                "select current_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if row is None:
                raise ValueError("User does not exist")

            current_balance = row["current_balance"]
            if current_balance is None:
                return None

            new_balance = int(current_balance) + amount
            conn.execute(
                "update users set current_balance = ? where telegram_id = ?",
                (new_balance, telegram_id),
            )
            conn.execute(
                """
                insert into balance_events (telegram_id, amount, source, created_at)
                values (?, ?, ?, ?)
                """,
                (telegram_id, new_balance, "income", now_iso()),
            )
            self.insert_action(
                conn,
                telegram_id,
                "add_income",
                amount=amount,
                old_balance=int(current_balance),
                new_balance=new_balance,
            )
        return new_balance

    def set_goal_date(self, telegram_id: int, goal_date: date) -> None:
        with self.session() as conn:
            conn.execute(
                "update users set goal_date = ? where telegram_id = ?",
                (goal_date.isoformat(), telegram_id),
            )

    def set_reminder_time(self, telegram_id: int, reminder_time: str) -> None:
        with self.session() as conn:
            conn.execute(
                "update users set reminder_time = ? where telegram_id = ?",
                (reminder_time, telegram_id),
            )

    def set_budget_mode(self, telegram_id: int, budget_mode: str) -> None:
        with self.session() as conn:
            conn.execute(
                "update users set budget_mode = ? where telegram_id = ?",
                (budget_mode, telegram_id),
            )

    def set_savings_balance(self, telegram_id: int, amount: int) -> None:
        with self.session() as conn:
            row = conn.execute(
                "select savings_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            old_savings = int(row["savings_balance"] or 0) if row is not None else None
            conn.execute(
                "update users set savings_balance = ? where telegram_id = ?",
                (amount, telegram_id),
            )
            self.insert_action(
                conn,
                telegram_id,
                "set_savings",
                amount=amount,
                old_savings=old_savings,
                new_savings=amount,
            )

    def add_savings(self, telegram_id: int, amount: int) -> int:
        with self.session() as conn:
            row = conn.execute(
                "select savings_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if row is None:
                raise ValueError("User does not exist")
            new_balance = int(row["savings_balance"] or 0) + amount
            conn.execute(
                "update users set savings_balance = ? where telegram_id = ?",
                (new_balance, telegram_id),
            )
            self.insert_action(
                conn,
                telegram_id,
                "add_savings",
                amount=amount,
                old_savings=int(row["savings_balance"] or 0),
                new_savings=new_balance,
            )
        return new_balance

    def add_expense(
        self,
        telegram_id: int,
        amount: int,
        category: str,
        comment: str | None = None,
        created_at: datetime | None = None,
    ) -> int | None:
        with self.session() as conn:
            row = conn.execute(
                "select current_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if row is None:
                raise ValueError("User does not exist")

            current_balance = row["current_balance"]
            new_balance = None
            if current_balance is not None:
                new_balance = int(current_balance) - amount
                conn.execute(
                    "update users set current_balance = ? where telegram_id = ?",
                    (new_balance, telegram_id),
                )

            cursor = conn.execute(
                """
                insert into expenses (telegram_id, amount, category, comment, created_at)
                values (?, ?, ?, ?, ?)
                """,
                (
                    telegram_id,
                    amount,
                    category,
                    comment,
                    (created_at or datetime.now()).replace(microsecond=0).isoformat(),
                ),
            )
            self.insert_action(
                conn,
                telegram_id,
                "add_expense",
                entity_id=cursor.lastrowid,
                amount=amount,
                old_balance=int(current_balance) if current_balance is not None else None,
                new_balance=new_balance,
                details={"category": category, "comment": comment},
            )

        return new_balance

    def today_expenses_sum(self, telegram_id: int, today: date) -> int:
        start = today.isoformat()
        end = today.isoformat() + "T23:59:59"
        with self.session() as conn:
            row = conn.execute(
                """
                select coalesce(sum(amount), 0) as total
                from expenses
                where telegram_id = ? and created_at between ? and ?
                """,
                (telegram_id, start, end),
            ).fetchone()
        return int(row["total"])

    def expenses_by_category_today(self, telegram_id: int, today: date) -> list[dict[str, Any]]:
        start = today.isoformat()
        end = today.isoformat() + "T23:59:59"
        with self.session() as conn:
            rows = conn.execute(
                """
                select category, sum(amount) as total
                from expenses
                where telegram_id = ? and created_at between ? and ?
                group by category
                order by total desc
                """,
                (telegram_id, start, end),
            ).fetchall()
        return [{"category": row["category"], "total": int(row["total"])} for row in rows]

    def recent_expenses(self, telegram_id: int, limit: int = 10) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                select amount, category, comment, created_at
                from expenses
                where telegram_id = ?
                order by id desc
                limit ?
                """,
                (telegram_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def expenses_for_date(self, telegram_id: int, target_date: date) -> list[dict[str, Any]]:
        start = target_date.isoformat()
        end = target_date.isoformat() + "T23:59:59"
        with self.session() as conn:
            rows = conn.execute(
                """
                select amount, category, comment, created_at
                from expenses
                where telegram_id = ? and created_at between ? and ?
                order by id desc
                """,
                (telegram_id, start, end),
            ).fetchall()
        return [dict(row) for row in rows]

    def expenses_between(
        self,
        telegram_id: int,
        start_date: date,
        end_date: date,
    ) -> list[dict[str, Any]]:
        start = start_date.isoformat()
        end = end_date.isoformat() + "T23:59:59"
        with self.session() as conn:
            rows = conn.execute(
                """
                select amount, category, comment, created_at
                from expenses
                where telegram_id = ? and created_at between ? and ?
                order by id desc
                """,
                (telegram_id, start, end),
            ).fetchall()
        return [dict(row) for row in rows]

    def all_expenses(self, telegram_id: int) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                select amount, category, comment, created_at
                from expenses
                where telegram_id = ?
                order by id asc
                """,
                (telegram_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_actions(self, telegram_id: int, limit: int = 10) -> list[dict[str, Any]]:
        with self.session() as conn:
            rows = conn.execute(
                """
                select *
                from action_log
                where telegram_id = ?
                order by id desc
                limit ?
                """,
                (telegram_id, limit),
            ).fetchall()

        actions = []
        for row in rows:
            item = dict(row)
            item["details"] = json.loads(item["details"] or "{}")
            actions.append(item)
        return actions

    def undo_last_expense(self, telegram_id: int) -> dict[str, Any] | None:
        with self.session() as conn:
            expense = conn.execute(
                """
                select id, amount, category, comment, created_at
                from expenses
                where telegram_id = ?
                order by id desc
                limit 1
                """,
                (telegram_id,),
            ).fetchone()
            if expense is None:
                return None

            user = conn.execute(
                "select current_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if user is None:
                raise ValueError("User does not exist")

            amount = int(expense["amount"])
            current_balance = user["current_balance"]
            new_balance = None
            if current_balance is not None:
                new_balance = int(current_balance) + amount
                conn.execute(
                    "update users set current_balance = ? where telegram_id = ?",
                    (new_balance, telegram_id),
                )
                conn.execute(
                    """
                    insert into balance_events (telegram_id, amount, source, created_at)
                    values (?, ?, ?, ?)
                    """,
                    (telegram_id, new_balance, "undo_expense", now_iso()),
                )

            conn.execute("delete from expenses where id = ?", (expense["id"],))

        result = dict(expense)
        result["new_balance"] = new_balance
        return result

    def edit_last_expense(
        self,
        telegram_id: int,
        amount: int,
        category: str | None = None,
        comment: str | None = None,
    ) -> dict[str, Any] | None:
        with self.session() as conn:
            expense = conn.execute(
                """
                select id, amount, category, comment, created_at
                from expenses
                where telegram_id = ?
                order by id desc
                limit 1
                """,
                (telegram_id,),
            ).fetchone()
            if expense is None:
                return None

            user = conn.execute(
                "select current_balance from users where telegram_id = ?",
                (telegram_id,),
            ).fetchone()
            if user is None:
                raise ValueError("User does not exist")

            old_amount = int(expense["amount"])
            new_category = category or expense["category"]
            new_comment = comment if comment is not None else expense["comment"]
            current_balance = user["current_balance"]
            new_balance = None
            if current_balance is not None:
                new_balance = int(current_balance) + old_amount - amount
                conn.execute(
                    "update users set current_balance = ? where telegram_id = ?",
                    (new_balance, telegram_id),
                )
                conn.execute(
                    """
                    insert into balance_events (telegram_id, amount, source, created_at)
                    values (?, ?, ?, ?)
                    """,
                    (telegram_id, new_balance, "edit_expense", now_iso()),
                )

            conn.execute(
                """
                update expenses
                set amount = ?, category = ?, comment = ?
                where id = ?
                """,
                (amount, new_category, new_comment, expense["id"]),
            )
            self.insert_action(
                conn,
                telegram_id,
                "edit_expense",
                entity_id=expense["id"],
                amount=amount,
                old_balance=int(current_balance) if current_balance is not None else None,
                new_balance=new_balance,
                details={
                    "old_amount": old_amount,
                    "old_category": expense["category"],
                    "old_comment": expense["comment"],
                    "new_category": new_category,
                    "new_comment": new_comment,
                },
            )

        result = dict(expense)
        result["old_amount"] = old_amount
        result["amount"] = amount
        result["category"] = new_category
        result["comment"] = new_comment
        result["new_balance"] = new_balance
        return result

    def undo_last_action(self, telegram_id: int) -> dict[str, Any] | None:
        with self.session() as conn:
            action = conn.execute(
                """
                select *
                from action_log
                where telegram_id = ?
                order by id desc
                limit 1
                """,
                (telegram_id,),
            ).fetchone()
            if action is None:
                return self._undo_last_expense_in_session(conn, telegram_id)

            action_type = action["action_type"]
            details = json.loads(action["details"] or "{}")

            if action_type == "add_expense":
                conn.execute("delete from expenses where id = ?", (action["entity_id"],))
                if action["old_balance"] is not None:
                    conn.execute(
                        "update users set current_balance = ? where telegram_id = ?",
                        (action["old_balance"], telegram_id),
                    )
            elif action_type == "edit_expense":
                conn.execute(
                    """
                    update expenses
                    set amount = ?, category = ?, comment = ?
                    where id = ?
                    """,
                    (
                        int(details["old_amount"]),
                        details["old_category"],
                        details.get("old_comment"),
                        action["entity_id"],
                    ),
                )
                if action["old_balance"] is not None:
                    conn.execute(
                        "update users set current_balance = ? where telegram_id = ?",
                        (action["old_balance"], telegram_id),
                    )
            elif action_type in {"add_income", "set_balance"}:
                conn.execute(
                    "update users set current_balance = ? where telegram_id = ?",
                    (action["old_balance"], telegram_id),
                )
            elif action_type in {"add_savings", "set_savings"}:
                conn.execute(
                    "update users set savings_balance = ? where telegram_id = ?",
                    (action["old_savings"], telegram_id),
                )
            else:
                return None

            conn.execute("delete from action_log where id = ?", (action["id"],))

        result = dict(action)
        result["details"] = details
        return result

    def _undo_last_expense_in_session(
        self,
        conn: sqlite3.Connection,
        telegram_id: int,
    ) -> dict[str, Any] | None:
        expense = conn.execute(
            """
            select id, amount, category, comment, created_at
            from expenses
            where telegram_id = ?
            order by id desc
            limit 1
            """,
            (telegram_id,),
        ).fetchone()
        if expense is None:
            return None

        user = conn.execute(
            "select current_balance from users where telegram_id = ?",
            (telegram_id,),
        ).fetchone()
        if user is None:
            raise ValueError("User does not exist")

        amount = int(expense["amount"])
        current_balance = user["current_balance"]
        new_balance = None
        if current_balance is not None:
            new_balance = int(current_balance) + amount
            conn.execute(
                "update users set current_balance = ? where telegram_id = ?",
                (new_balance, telegram_id),
            )

        conn.execute("delete from expenses where id = ?", (expense["id"],))
        result = dict(expense)
        result["action_type"] = "add_expense"
        result["new_balance"] = new_balance
        return result
