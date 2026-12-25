"""Human-in-the-loop approval store gating all ticket creation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from aiops.tools.tickets import TicketSeverity, TicketStore, create_ticket


@dataclass
class PendingTicket:
    """A proposed ticket awaiting explicit human approval."""

    id: str
    title: str
    body: str
    severity: TicketSeverity
    status: str = "pending"
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    ticket_id: str | None = None


class ApprovalStore:
    """Stores pending ticket requests; ``approve(id)`` is the sole path to ``create_ticket``."""

    def __init__(self, ticket_store: TicketStore) -> None:
        self._ticket_store = ticket_store
        self._pending: dict[str, PendingTicket] = {}

    def propose(
        self,
        title: str,
        body: str,
        severity: TicketSeverity | str = TicketSeverity.SEV3,
    ) -> PendingTicket:
        """Record a pending ticket without creating it in the backing store."""
        item = PendingTicket(
            id=str(uuid4()),
            title=title,
            body=body,
            severity=TicketSeverity(severity),
        )
        self._pending[item.id] = item
        return item

    def get(self, approval_id: str) -> PendingTicket | None:
        """Return a pending or approved item by ID."""
        return self._pending.get(approval_id)

    def approve(self, approval_id: str) -> dict[str, Any]:
        """Approve a pending ticket and create it exactly once."""
        item = self._pending.get(approval_id)
        if item is None:
            raise KeyError(f"Unknown approval request: {approval_id}")
        if item.status == "approved":
            raise ValueError(f"Approval request {approval_id} has already been approved")

        ticket = create_ticket(
            self._ticket_store,
            title=item.title,
            body=item.body,
            severity=item.severity,
        )
        item.status = "approved"
        item.ticket_id = ticket["id"]
        return ticket
