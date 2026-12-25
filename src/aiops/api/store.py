"""Report storage protocol and default in-memory implementation."""

from __future__ import annotations

from typing import Any, Protocol


class ReportStore(Protocol):
    """Persistence interface for investigation reports (swap for DB later)."""

    def save(self, report: dict[str, Any]) -> None: ...

    def get(self, report_id: str) -> dict[str, Any] | None: ...

    def list_all(self) -> list[dict[str, Any]]: ...


class InMemoryReportStore:
    """Thread-friendly dict-backed report store for local dev and tests."""

    def __init__(self) -> None:
        self._reports: dict[str, dict[str, Any]] = {}

    def save(self, report: dict[str, Any]) -> None:
        self._reports[report["id"]] = report

    def get(self, report_id: str) -> dict[str, Any] | None:
        return self._reports.get(report_id)

    def list_all(self) -> list[dict[str, Any]]:
        return sorted(
            self._reports.values(),
            key=lambda item: item.get("created_at", ""),
            reverse=True,
        )
