import json
import sqlite3
from pathlib import Path
from typing import Any


DB_PATH = Path("docverifier.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_name TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size_bytes INTEGER NOT NULL,
                document_hash TEXT,
                verdict TEXT,
                confidence_percentage REAL DEFAULT 0,
                risk_level TEXT,
                suspicious INTEGER DEFAULT 0,
                page_count INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                report_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def insert_analysis(record: dict[str, Any]) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (
                document_name,
                file_type,
                file_size_bytes,
                document_hash,
                verdict,
                confidence_percentage,
                risk_level,
                suspicious,
                page_count,
                created_at,
                report_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["document_name"],
                record["file_type"],
                record["file_size_bytes"],
                record.get("document_hash"),
                record.get("verdict"),
                record.get("confidence_percentage", 0),
                record.get("risk_level"),
                1 if record.get("suspicious") else 0,
                record.get("page_count", 1),
                record["created_at"],
                json.dumps(record["report"], ensure_ascii=False),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_analyses(limit: int = 50) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM analyses
            ORDER BY datetime(created_at) DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_analysis(analysis_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM analyses WHERE id = ?",
            (analysis_id,),
        ).fetchone()
    return dict(row) if row else None
