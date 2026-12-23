"""Small PostgreSQL-backed note store."""

from __future__ import annotations

import os
from typing import Any

import psycopg
from psycopg.rows import dict_row


class PostgresNoteStore:
    """Open short-lived connections to the configured PostgreSQL database."""

    def __init__(self, database_url: str | None = None) -> None:
        self.database_url = database_url or os.getenv(
            "DATABASE_URL", "postgresql://notes@localhost:5432/notes"
        )

    def check(self) -> None:
        with psycopg.connect(self.database_url) as connection:
            connection.execute("SELECT 1")

    def list_notes(self) -> list[dict[str, Any]]:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            return connection.execute(
                "SELECT id, content, created_at FROM notes ORDER BY id"
            ).fetchall()

    def create_note(self, content: str) -> dict[str, Any]:
        with psycopg.connect(self.database_url, row_factory=dict_row) as connection:
            note = connection.execute(
                """
                INSERT INTO notes (content)
                VALUES (%s)
                RETURNING id, content, created_at
                """,
                (content,),
            ).fetchone()
        if note is None:
            raise RuntimeError("PostgreSQL did not return the created note")
        return note
