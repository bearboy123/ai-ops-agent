import pytest

from aiops.tools.tickets import SqliteTicketStore, TicketSeverity, TicketStore, create_ticket


def test_sqlite_ticket_store_creates_and_lists_tickets() -> None:
    store = SqliteTicketStore(":memory:")
    try:
        assert isinstance(store, TicketStore)
        ticket = create_ticket(store, "API 5xx spike", "Observed timeouts", TicketSeverity.SEV2)
        assert ticket["id"].startswith("INC-")
        assert ticket["title"] == "API 5xx spike"
        assert ticket["severity"] == "SEV2"
        listed = store.list_tickets()
        assert len(listed) == 1
        assert listed[0]["id"] == ticket["id"]
    finally:
        store.close()


def test_create_ticket_rejects_invalid_severity() -> None:
    store = SqliteTicketStore(":memory:")
    try:
        with pytest.raises(ValueError):
            create_ticket(store, "Bad sev", "details", "CRITICAL")
    finally:
        store.close()
