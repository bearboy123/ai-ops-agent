"""Local SQLite ticket store implementing the TicketStore protocol."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable
from uuid import uuid4


class TicketSeverity(StrEnum):
    """Supported incident ticket severity levels."""

    SEV1 = "SEV1"
    SEV2 = "SEV2"
    SEV3 = "SEV3"
    SEV4 = "SEV4"


@runtime_checkable
class TicketStore(Protocol):
    """Adapter interface for creating and reading incident tickets."""

    def create_ticket(self, title: str, body: str, severity: TicketSeverity) -> dict[str, Any]: ...


class SqliteTicketStore:
    """SQLite-backed ticket store suitable for local dev, demos, and tests."""

    def __init__(self, db_path: str = "tickets.db") -> None:
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                severity TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def create_ticket(self, title: str, body: str, severity: TicketSeverity) -> dict[str, Any]:
        sev = TicketSeverity(severity)
        ticket = {
            "id": f"INC-{uuid4().hex[:8].upper()}",
            "title": title,
            "body": body,
            "severity": sev.value,
            "created_at": datetime.now(UTC).isoformat(),
        }
        self._conn.execute(
            "INSERT INTO tickets (id, title, body, severity, created_at) VALUES (?, ?, ?, ?, ?)",
            (ticket["id"], ticket["title"], ticket["body"], ticket["severity"], ticket["created_at"]),
        )
        self._conn.commit()
        return ticket

    def list_tickets(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, title, body, severity, created_at FROM tickets ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self._conn.close()


def create_ticket(
    store: TicketStore,
    title: str,
    body: str,
    severity: TicketSeverity | str,
) -> dict[str, Any]:
    """Create a ticket via the provided store after validating severity."""
    return store.create_ticket(title=title, body=body, severity=TicketSeverity(severity))
