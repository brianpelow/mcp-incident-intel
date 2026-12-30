"""Dynatrace REST API v2 client."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

from mcpincident.clients import SourceError


@dataclass
class Problem:
    """A Dynatrace problem card."""

    id: str
    title: str
    status: str
    severity: str
    affected_entities: list[str]
    root_cause: str
    start_time: str
    impact_level: str


@dataclass
class SloStatus:
    """Dynatrace SLO burn rate and error budget."""

    name: str
    status: str
    error_budget_remaining: float
    burn_rate: float
    target: float
    evaluated_percentage: float


@dataclass
class ServiceTopology:
    """Upstream and downstream dependencies for a service."""

    service_name: str
    upstream: list[str]
    downstream: list[str]
    entity_id: str = ""


class DynatraceClient:
    """Client for the Dynatrace REST API v2."""

    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: int = 30,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.transport = transport

    @property
    def source(self) -> str:
        return "dynatrace" if self.token and self.base_url else "sample"

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Api-Token {self.token}", "Accept": "application/json"}
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.get(f"{self.base_url}{path}", headers=headers, params=params)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SourceError(f"Dynatrace could not be read: {exc}") from exc

    def get_problems(self, limit: int = 10) -> list[Problem]:
        """Fetch open problems."""
        if self.source == "sample":
            return _mock_problems()
        data = self._get(
            "/api/v2/problems", {"problemSelector": 'status("open")', "pageSize": limit}
        )
        return [_parse_problem(p) for p in data.get("problems", [])]

    def get_slo_status(self, slo_id: str = "") -> list[SloStatus]:
        """Fetch SLO status. The list call only calculates values with evaluate=true."""
        if self.source == "sample":
            return _mock_slos()
        if slo_id:
            return [_parse_slo(self._get(f"/api/v2/slo/{quote(slo_id, safe='')}"))]
        data = self._get("/api/v2/slo", {"evaluate": "true", "pageSize": 25})
        return [_parse_slo(s) for s in data.get("slo", [])]

    def get_service_topology(self, service_name: str) -> ServiceTopology | None:
        """Fetch upstream and downstream services, or None if the service is unknown."""
        if self.source == "sample":
            return _mock_topology(service_name)
        name = service_name.replace("~", "~~").replace('"', '~"')
        data = self._get(
            "/api/v2/entities",
            {
                "entitySelector": f'type("SERVICE"),entityName.equals("{name}")',
                "fields": "+toRelationships.calls,+fromRelationships.calls",
            },
        )
        entities = data.get("entities", [])
        if not entities:
            return None
        neighbours = {
            e["id"] for side in ("toRelationships", "fromRelationships")
            for e in entities[0].get(side, {}).get("calls", [])
        }
        names: dict[str, str] = {}
        if neighbours:
            ids = ",".join(f'"{i}"' for i in sorted(neighbours))
            found = self._get(
                "/api/v2/entities", {"entitySelector": f"entityId({ids})", "pageSize": 500}
            )
            names = {e["entityId"]: e.get("displayName", "") for e in found.get("entities", [])}
        return _parse_topology(entities[0], service_name, names)


def _parse_problem(data: dict[str, Any]) -> Problem:
    return Problem(
        id=data.get("problemId", ""),
        title=data.get("title", ""),
        status=data.get("status", ""),
        severity=data.get("severityLevel", ""),
        affected_entities=[e.get("name", "") for e in data.get("affectedEntities", [])],
        root_cause=data.get("rootCauseEntity", {}).get("name", "unknown")
        if data.get("rootCauseEntity")
        else "unknown",
        start_time=str(data.get("startTime", "")),
        impact_level=data.get("impactLevel", ""),
    )


def _parse_slo(data: dict[str, Any]) -> SloStatus:
    target = float(data.get("target", 99.9))
    # errorBudget is in percentage points above target; report the share left.
    allowance = 100.0 - target
    budget = float(data.get("errorBudget", 0)) / allowance * 100 if allowance > 0 else 0.0
    return SloStatus(
        name=data.get("name", ""),
        status=data.get("status", ""),
        error_budget_remaining=max(0.0, min(100.0, budget)),
        burn_rate=float((data.get("errorBudgetBurnRate") or {}).get("burnRateValue") or 0),
        target=target,
        evaluated_percentage=float(data.get("evaluatedPercentage", -1)),
    )


def _parse_topology(
    data: dict[str, Any], service_name: str, names: dict[str, str]
) -> ServiceTopology:
    """Callers are upstream (toRelationships.calls); callees are downstream."""

    def side(key: str) -> list[str]:
        calls = data.get(key, {}).get("calls", [])
        return sorted(names.get(e["id"]) or e["id"] for e in calls)

    return ServiceTopology(
        service_name=service_name,
        entity_id=data.get("entityId", ""),
        upstream=side("toRelationships"),
        downstream=side("fromRelationships"),
    )


def _mock_problems() -> list[Problem]:
    return [
        Problem(
            id="P-001",
            title="Response time degradation on payments-service",
            status="OPEN",
            severity="PERFORMANCE",
            affected_entities=["payments-service", "payments-db"],
            root_cause="payments-db",
            start_time="2026-04-12T02:00:00Z",
            impact_level="SERVICE",
        ),
    ]


def _mock_slos() -> list[SloStatus]:
    return [
        SloStatus(
            name="Payments API Availability",
            status="WARNING",
            error_budget_remaining=12.0,
            burn_rate=3.2,
            target=99.9,
            evaluated_percentage=99.912,
        ),
    ]


def _mock_topology(service_name: str) -> ServiceTopology:
    return ServiceTopology(
        service_name=service_name,
        upstream=["api-gateway", "auth-service"],
        downstream=["payments-db", "fx-rate-service", "audit-service"],
    )
