import asyncio
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone


class Database:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    async def init(self) -> None:
        await asyncio.to_thread(self._init_sync)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sync(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    phone_number TEXT,
                    first_seen TEXT NOT NULL,
                    last_seen TEXT NOT NULL
                )
                """
            )
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(users)").fetchall()
            }
            if "phone_number" not in columns:
                conn.execute("ALTER TABLE users ADD COLUMN phone_number TEXT")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    query TEXT,
                    search_type TEXT NOT NULL,
                    success INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    async def upsert_user(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
    ) -> None:
        await asyncio.to_thread(
            self._upsert_user_sync, user_id, username, full_name
        )

    def _upsert_user_sync(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users(
                    user_id, username, full_name, phone_number, first_seen, last_seen
                )
                VALUES(?, ?, ?, NULL, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username=excluded.username,
                    full_name=excluded.full_name,
                    last_seen=excluded.last_seen
                """,
                (user_id, username, full_name, now, now),
            )
            conn.commit()

    async def set_user_phone(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
        phone_number: str,
    ) -> None:
        await asyncio.to_thread(
            self._set_user_phone_sync,
            user_id,
            username,
            full_name,
            phone_number,
        )

    def _set_user_phone_sync(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
        phone_number: str,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users(
                    user_id, username, full_name, phone_number, first_seen, last_seen
                )
                VALUES(?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username=excluded.username,
                    full_name=excluded.full_name,
                    phone_number=excluded.phone_number,
                    last_seen=excluded.last_seen
                """,
                (user_id, username, full_name, phone_number, now, now),
            )
            conn.commit()

    async def get_user(self, user_id: int) -> dict[str, str | int | None] | None:
        return await asyncio.to_thread(self._get_user_sync, user_id)

    def _get_user_sync(self, user_id: int) -> dict[str, str | int | None] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_id, username, full_name, phone_number, first_seen, last_seen
                FROM users
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
        return dict(row) if row else None

    async def log_search(
        self,
        user_id: int,
        query: str | None,
        search_type: str,
        success: bool,
    ) -> None:
        await asyncio.to_thread(
            self._log_search_sync,
            user_id,
            query,
            search_type,
            success,
        )

    def _log_search_sync(
        self,
        user_id: int,
        query: str | None,
        search_type: str,
        success: bool,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO searches(user_id, query, search_type, success, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, query, search_type, int(success), now),
            )
            conn.commit()

    async def get_stats(self) -> dict[str, int]:
        return await asyncio.to_thread(self._get_stats_sync)

    def _get_stats_sync(self) -> dict[str, int]:
        with self._connect() as conn:
            users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            searches = conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0]
            text_searches = conn.execute(
                "SELECT COUNT(*) FROM searches WHERE search_type='text'"
            ).fetchone()[0]
            audio_searches = conn.execute(
                "SELECT COUNT(*) FROM searches WHERE search_type='audio'"
            ).fetchone()[0]
            success = conn.execute(
                "SELECT COUNT(*) FROM searches WHERE success=1"
            ).fetchone()[0]
        return {
            "users": users,
            "searches": searches,
            "text_searches": text_searches,
            "audio_searches": audio_searches,
            "success": success,
        }

    async def export_searches(self, days: int = 7) -> list[dict[str, str | int | None]]:
        return await asyncio.to_thread(self._export_searches_sync, days)

    def _export_searches_sync(self, days: int) -> list[dict[str, str | int | None]]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    searches.id,
                    searches.created_at,
                    searches.query,
                    searches.search_type,
                    searches.success,
                    users.user_id,
                    users.username,
                    users.full_name,
                    users.phone_number
                FROM searches
                LEFT JOIN users ON users.user_id = searches.user_id
                WHERE searches.created_at >= ?
                ORDER BY searches.created_at DESC
                """,
                (since.isoformat(),),
            ).fetchall()
        return [dict(row) for row in rows]

