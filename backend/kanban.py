"""
kanban.py - job application tracker helpers.
"""

from __future__ import annotations

import logging

from db import get_db_connection

log = logging.getLogger(__name__)


def get_kanban_board(user_id: int) -> dict:
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT job_id, title, company, location, match_score, col, added_at "
            "FROM kanban_cards WHERE user_id=? ORDER BY added_at ASC",
            (user_id,),
        ).fetchall()
        board: dict = {"Saved": [], "Applied": [], "Interview": [], "Offer/Rejected": []}
        for row in rows:
            col = row["col"]
            if col in board:
                board[col].append({
                    "id": row["job_id"],
                    "title": row["title"],
                    "company": row["company"],
                    "location": row["location"],
                    "matchScore": row["match_score"],
                    "column": col,
                    "addedAt": row["added_at"],
                })
        return board
    finally:
        conn.close()


def add_kanban_card(user_id: int, job: dict) -> dict:
    conn = get_db_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM kanban_cards WHERE user_id=? AND job_id=?",
            (user_id, job["id"]),
        ).fetchone()
        if existing:
            return {"success": True, "duplicate": True}

        conn.execute(
            "INSERT INTO kanban_cards "
            "(user_id, job_id, title, company, location, match_score, col) "
            "VALUES (?, ?, ?, ?, ?, ?, 'Saved')",
            (
                user_id,
                job["id"],
                job["title"],
                job["company"],
                job.get("location", ""),
                job.get("matchScore", 0),
            ),
        )
        conn.commit()
        return {"success": True, "duplicate": False}
    except Exception as exc:
        log.error("add_kanban_card error: %s", exc)
        return {"success": False, "error": str(exc)}
    finally:
        conn.close()


def move_kanban_card(user_id: int, job_id: int, column: str) -> dict:
    if column not in {"Saved", "Applied", "Interview", "Offer/Rejected"}:
        return {"success": False, "error": "Invalid column"}
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE kanban_cards SET col=? WHERE user_id=? AND job_id=?",
            (column, user_id, job_id),
        )
        conn.commit()
        return {"success": True}
    finally:
        conn.close()


def remove_kanban_card(user_id: int, job_id: int) -> dict:
    conn = get_db_connection()
    try:
        conn.execute(
            "DELETE FROM kanban_cards WHERE user_id=? AND job_id=?",
            (user_id, job_id),
        )
        conn.commit()
        return {"success": True}
    finally:
        conn.close()
