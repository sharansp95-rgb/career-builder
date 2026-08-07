"""
db.py - SQLite connection, schema initialisation, migrations, and DB utilities.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from contextlib import closing

from dotenv import load_dotenv

log = logging.getLogger(__name__)

DB_PATH = os.environ.get("TEST_DB_PATH") or os.path.join(os.path.dirname(__file__), "users.db")
_BACKEND_ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(_BACKEND_ENV_PATH)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db() -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with closing(conn.cursor()) as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    google_id TEXT,
                    role TEXT DEFAULT NULL,
                    is_verified INTEGER DEFAULT 0,
                    verified INTEGER DEFAULT 0,
                    phone TEXT DEFAULT NULL,
                    linkedin_url TEXT DEFAULT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    message TEXT NOT NULL,
                    company TEXT,
                    job_title TEXT,
                    required_skills TEXT,
                    recruiter_email TEXT,
                    recruiter_name TEXT,
                    is_read INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS resumes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL UNIQUE,
                    resume_text TEXT NOT NULL,
                    skills TEXT NOT NULL,
                    file_name TEXT,
                    file_data BLOB DEFAULT NULL,
                    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS kanban_cards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    job_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    location TEXT DEFAULT '',
                    match_score INTEGER DEFAULT 0,
                    col TEXT NOT NULL DEFAULT 'Saved',
                    added_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, job_id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ai_conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    user_message TEXT NOT NULL,
                    ai_response TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recommendation_cache (
                    user_id INTEGER PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    job_id INTEGER NOT NULL,
                    job_title TEXT NOT NULL,
                    company TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, job_id),
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS resume_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    resume_text TEXT NOT NULL,
                    skills_json TEXT NOT NULL,
                    added_skills_json TEXT DEFAULT '[]',
                    removed_skills_json TEXT DEFAULT '[]',
                    file_name TEXT,
                    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS recent_searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    job_title TEXT NOT NULL,
                    snippet TEXT DEFAULT '',
                    searched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS used_tokens (
                    token_hash TEXT PRIMARY KEY,
                    used_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS company_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name TEXT NOT NULL,
                    reviewer_name TEXT NOT NULL,
                    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                    review_text TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()


def _add_column(conn, table: str, column: str, sql: str) -> None:
    columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in columns:
        try:
            conn.execute(sql)
            log.info("Migration: added %s.%s", table, column)
        except Exception as exc:
            log.warning("Migration skipped for %s.%s: %s", table, column, exc)


def migrate_db() -> None:
    """Safely add missing columns and tables to the DB."""
    init_db()
    conn = get_db_connection()
    try:
        for col, sql in [
            ("is_verified", "ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 1"),
            ("role", "ALTER TABLE users ADD COLUMN role TEXT DEFAULT NULL"),
            ("google_id", "ALTER TABLE users ADD COLUMN google_id TEXT"),
            ("created_at", "ALTER TABLE users ADD COLUMN created_at DATETIME DEFAULT NULL"),
            ("verified", "ALTER TABLE users ADD COLUMN verified INTEGER DEFAULT 1"),
            ("phone", "ALTER TABLE users ADD COLUMN phone TEXT DEFAULT NULL"),
            ("linkedin_url", "ALTER TABLE users ADD COLUMN linkedin_url TEXT DEFAULT NULL"),
        ]:
            _add_column(conn, "users", col, sql)

        for col, sql in [
            ("file_data", "ALTER TABLE resumes ADD COLUMN file_data BLOB DEFAULT NULL"),
        ]:
            _add_column(conn, "resumes", col, sql)

        for col, sql in [
            ("job_title", "ALTER TABLE notifications ADD COLUMN job_title TEXT"),
            ("recruiter_name", "ALTER TABLE notifications ADD COLUMN recruiter_name TEXT"),
        ]:
            _add_column(conn, "notifications", col, sql)

        for col, sql in [
            ("added_skills_json", "ALTER TABLE resume_versions ADD COLUMN added_skills_json TEXT DEFAULT '[]'"),
            ("removed_skills_json", "ALTER TABLE resume_versions ADD COLUMN removed_skills_json TEXT DEFAULT '[]'"),
        ]:
            _add_column(conn, "resume_versions", col, sql)

        conn.execute("DROP TABLE IF EXISTS otp_table")
        conn.execute("DROP TABLE IF EXISTS otps")
        conn.execute("UPDATE users SET is_verified=1, verified=1 WHERE is_verified IS NULL")
        conn.commit()
        log.info("migrate_db() completed successfully.")
    except Exception as exc:
        log.error("migrate_db() failed: %s", exc)
    finally:
        conn.close()


def reset_db() -> None:
    """Clear all records from database tables for fresh testing."""
    conn = get_db_connection()
    try:
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        for table in tables:
            table_name = table["name"]
            if table_name.startswith("sqlite_"):
                if table_name == "sqlite_sequence":
                    conn.execute("DELETE FROM sqlite_sequence")
                continue
            conn.execute(f"DELETE FROM {table_name}")
        conn.commit()
        log.info("Database cleared for fresh testing")
    finally:
        conn.close()


def cleanup_old_resume_versions(user_id: int, keep: int = 3) -> None:
    """Delete resume_versions for user_id beyond the most-recent `keep` entries."""
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT id FROM resume_versions WHERE user_id=? ORDER BY uploaded_at DESC, id DESC",
            (user_id,),
        ).fetchall()
        ids_to_delete = [r["id"] for r in rows[keep:]]
        if ids_to_delete:
            conn.execute(
                f"DELETE FROM resume_versions WHERE id IN ({','.join('?' * len(ids_to_delete))})",
                ids_to_delete,
            )
            conn.commit()
            log.info("Pruned %d old resume version(s) for user %s", len(ids_to_delete), user_id)
    except Exception as exc:
        log.warning("cleanup_old_resume_versions failed for user %s: %s", user_id, exc)
    finally:
        conn.close()
