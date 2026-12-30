"""PagerDuty REST API client."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from mcpincident.clients import SourceError


@dataclass
class Incident:
    """A PagerDuty incident."""

    id: str
    title: str
    status: str
    severity: str
    service: str
    assignee: str
    created_at: str
    html_url: str
    body: str = ""


@dataclass
class OnCallEntry:
    """An on-call schedule entry."""

    user: str
    email: str
    schedule: str
    escalation_level: int


class PagerDutyClient:
    """Client for the PagerDuty REST API v2."""

    BASE_URL = "https://api.pagerduty.com"

    def __init__(
        self, token: str, timeout: int = 30, transport: httpx.BaseTransport | None = None
    ) -> None:
        self.token = token
        self.timeout = timeout
        self.transport = transport

    @property
    def source(self) -> str:
        return "pagerduty" if self.token else "sample"

    def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Authorization": f"Token token={self.token}",
            "Accept": "application/vnd.pagerduty+json;version=2",
        }
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.get(f"{self.BASE_URL}{path}", headers=headers, params=params)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SourceError(f"PagerDuty could not be read: {exc}") from exc

    def get_active_incidents(self, limit: int = 10) -> list[Incident]:
        """Fetch open incidents, however long they have been open."""
        if not self.token:
            return _mock_incidents()
        data = self._get(
            "/incidents",
            {
                "statuses[]": ["triggered", "acknowledged"],
                "date_range": "all",
                "limit": max(1, min(limit, 100)),
            },
        )
        return [_parse_incident(i) for i in data.get("incidents", [])]

    def get_oncall(self, escalation_policy_id: str = "") -> list[OnCallEntry]:
        """Fetch the current on-call roster."""
        if not self.token:
            return _mock_oncall()
        params: dict[str, Any] = {"include[]": "users", "limit": 100}
        if escalation_policy_id:
            params["escalation_policy_ids[]"] = escalation_policy_id
        return [_parse_oncall(o) for o in self._get("/oncalls", params).get("oncalls", [])]


def _parse_incident(data: dict[str, Any]) -> Incident:
    return Incident(
        id=data.get("id", ""),
        title=data.get("title", ""),
        status=data.get("status", ""),
        severity=(data.get("priority") or {}).get("summary") or data.get("urgency", "unknown"),
        service=(data.get("service") or {}).get("summary", ""),
        assignee=data.get("assignments", [{}])[0].get("assignee", {}).get("summary", "unassigned")
        if data.get("assignments")
        else "unassigned",
        created_at=data.get("created_at", ""),
        html_url=data.get("html_url", ""),
        body=data.get("body", {}).get("details", "") if data.get("body") else "",
    )


def _parse_oncall(data: dict[str, Any]) -> OnCallEntry:
    return OnCallEntry(
        user=data.get("user", {}).get("summary", ""),
        email=data.get("user", {}).get("email", ""),
        schedule=(data.get("schedule") or {}).get("summary", ""),
        escalation_level=data.get("escalation_level", 1),
    )


def _mock_incidents() -> list[Incident]:
    return [
        Incident(
            id="INC001",
            title="High payment latency detected",
            status="triggered",
            severity="high",
            service="payments-service",
            assignee="oncall@example.com",
            created_at="2026-04-12T02:00:00Z",
            html_url="https://example.pagerduty.com/incidents/INC001",
            body="P99 latency exceeded 2000ms threshold for 5 minutes.",
        ),
        Incident(
            id="INC002",
            title="FX rate service degraded",
            status="acknowledged",
            severity="medium",
            service="fx-rate-service",
            assignee="platform@example.com",
            created_at="2026-04-12T01:30:00Z",
            html_url="https://example.pagerduty.com/incidents/INC002",
            body="FX rate API returning 503 intermittently.",
        ),
    ]


def _mock_oncall() -> list[OnCallEntry]:
    return [
        OnCallEntry(
            user="Jane Smith",
            email="jane.smith@example.com",
            schedule="Payments Primary",
            escalation_level=1,
        ),
    ]
