"""SQLite persistence layer for WasteWise Agent."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator

from modules.schemas import CONFIRMED_ACTIONS


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "wastewise.db"


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Resolve the configured SQLite database path."""
    if db_path is not None:
        return Path(db_path)
    env_path = os.getenv("WASTEWISE_DB_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        if not p.is_absolute():
            p = Path(__file__).resolve().parent.parent / p
        return p
    return DEFAULT_DB_PATH


@contextmanager
def get_connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection with row access by column name."""
    target = resolve_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> Path:
    """Initialize SQLite tables if they do not already exist."""
    target = resolve_db_path(db_path)
    with get_connection(target) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                input_type TEXT NOT NULL,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL,
                recommended_action TEXT NOT NULL,
                analysis_mode TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS confirmed_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id TEXT,
                item_name TEXT NOT NULL,
                material TEXT NOT NULL,
                category TEXT NOT NULL,
                recommended_action TEXT NOT NULL,
                confirmed_action TEXT NOT NULL,
                weight_kg REAL NOT NULL,
                action_date TEXT NOT NULL,
                notes TEXT DEFAULT '',
                location TEXT DEFAULT '',
                analysis_mode TEXT NOT NULL DEFAULT 'live_ai',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_confirmed_actions_analysis_id
            ON confirmed_actions(analysis_id)
            WHERE analysis_id IS NOT NULL AND analysis_id != ''
            """
        )
    return target


def log_analysis(
    *,
    input_type: str,
    item_name: str,
    category: str,
    recommended_action: str,
    analysis_mode: str,
    db_path: str | Path | None = None,
) -> int:
    """Record an item analysis event (distinct from user-confirmed actions)."""
    init_db(db_path)
    now_iso = datetime.now().isoformat(timespec="seconds")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analysis_logs (
                input_type, item_name, category, recommended_action, analysis_mode, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (input_type, item_name, category, recommended_action, analysis_mode, now_iso),
        )
        return int(cursor.lastrowid)


def get_total_analyzed_count(db_path: str | Path | None = None) -> int:
    """Return total number of completed waste analyses."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM analysis_logs").fetchone()
        return int(row["cnt"]) if row else 0


def save_confirmed_action(
    *,
    item_name: str,
    material: str,
    category: str,
    recommended_action: str,
    confirmed_action: str,
    weight_kg: float,
    action_date: date | str | None = None,
    notes: str = "",
    location: str = "",
    analysis_mode: str = "live_ai",
    analysis_id: str | None = None,
    db_path: str | Path | None = None,
) -> tuple[int, bool]:
    """Persist a user-confirmed sustainability action.

    Returns (record_id, created_new) so duplicate clicks for the same analysis_id
    do not insert duplicate rows.
    """
    if confirmed_action not in CONFIRMED_ACTIONS:
        raise ValueError(f"Unsupported confirmed action: {confirmed_action}")
    if weight_kg is None or float(weight_kg) <= 0:
        raise ValueError("Weight must be a positive number in kilograms.")

    init_db(db_path)
    date_str = (
        action_date.isoformat()
        if isinstance(action_date, date)
        else (str(action_date).strip() if action_date else date.today().isoformat())
    )
    now_iso = datetime.now().isoformat(timespec="seconds")

    with get_connection(db_path) as conn:
        if analysis_id:
            existing = conn.execute(
                "SELECT id FROM confirmed_actions WHERE analysis_id = ?",
                (analysis_id,),
            ).fetchone()
            if existing:
                return int(existing["id"]), False

        cursor = conn.execute(
            """
            INSERT INTO confirmed_actions (
                analysis_id, item_name, material, category, recommended_action,
                confirmed_action, weight_kg, action_date, notes, location,
                analysis_mode, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis_id,
                item_name.strip(),
                material.strip(),
                category.strip(),
                recommended_action.strip(),
                confirmed_action,
                round(float(weight_kg), 3),
                date_str,
                notes.strip(),
                location.strip(),
                analysis_mode,
                now_iso,
            ),
        )
        return int(cursor.lastrowid), True


def get_confirmed_actions(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Fetch all confirmed user actions ordered newest first."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, analysis_id, item_name, material, category, recommended_action,
                   confirmed_action, weight_kg, action_date, notes, location,
                   analysis_mode, created_at
            FROM confirmed_actions
            ORDER BY action_date DESC, id DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def delete_confirmed_action(action_id: int, db_path: str | Path | None = None) -> bool:
    """Delete a single confirmed action record by ID."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM confirmed_actions WHERE id = ?", (int(action_id),))
        return cursor.rowcount > 0
