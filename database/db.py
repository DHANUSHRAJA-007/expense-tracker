"""SQLite database connection, schema creation, and default data seeding."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from config import Config

DEFAULT_CATEGORIES = {
    "income": ["Salary", "Freelance", "Business", "Other"],
    "expense": [
        "Food",
        "Transport",
        "Shopping",
        "Bills",
        "Entertainment",
        "Healthcare",
        "Education",
        "Other",
    ],
}


def get_utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Create and return a configured SQLite connection."""
    target_path = db_path or Config.DATABASE_PATH
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str | None = None):
    """Context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Initialize database tables and seed default categories if missing."""
    with db_session(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                is_default INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                UNIQUE (name, type)
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL CHECK (type IN ('income', 'expense')),
                amount REAL NOT NULL CHECK (amount > 0),
                category TEXT NOT NULL,
                category_id INTEGER,
                description TEXT NOT NULL DEFAULT '',
                date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
            );
            """
        )

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date DESC);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);"
        )

        now = get_utc_now_iso()
        for cat_type, names in DEFAULT_CATEGORIES.items():
            for name in names:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO categories (name, type, is_default, created_at)
                    VALUES (?, ?, 1, ?);
                    """,
                    (name, cat_type, now),
                )
