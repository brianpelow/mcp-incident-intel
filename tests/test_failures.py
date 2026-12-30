"""A failed read is an error. It is never answered with sample data."""

from __future__ import annotations

import httpx
import pytest

from mcpincident.clients import SourceError
from mcpincident.clients.dynatrace import DynatraceClient
from mcpincident.clients.pagerduty import PagerDutyClient
from mcpincident.core.config import ServerConfig
from mcpincident.tools.incidents import get_active_incidents

URL = "https://dt.example.com"


def reply(handler) -> httpx.MockTransport:
    return httpx.MockTransport(handler)


@pytest.mark.parametrize("code", [401, 429, 500])
def test_http_errors_raise(code: int) -> None:
    down = reply(lambda request: httpx.Response(code))
    pagerduty = PagerDutyClient("t", transport=down)
    dynatrace = DynatraceClient(URL, "t", transport=down)
    for call in (
        pagerduty.get_active_incidents,
        pagerduty.get_oncall,
        dynatrace.get_problems,
        dynatrace.get_slo_status,
        lambda: dynatrace.get_service_topology("payments"),
    ):
        with pytest.raises(SourceError):
            call()


def test_sample_results_say_so() -> None:
    assert get_active_incidents(ServerConfig())["source"] == "sample"


def test_unknown_service_is_not_given_a_topology() -> None:
    empty = reply(lambda request: httpx.Response(200, json={"entities": []}))
    assert DynatraceClient(URL, "t", transport=empty).get_service_topology("nope") is None


def test_topology_direction_and_names() -> None:
    service = {
        "entityId": "SERVICE-1",
        "toRelationships": {"calls": [{"id": "SERVICE-2", "type": "SERVICE"}]},
        "fromRelationships": {"calls": [{"id": "SERVICE-3", "type": "SERVICE"}]},
    }
    others = [
        {"entityId": "SERVICE-2", "displayName": "web"},
        {"entityId": "SERVICE-3", "displayName": "db"},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        by_id = request.url.params["entitySelector"].startswith("entityId")
        return httpx.Response(200, json={"entities": others if by_id else [service]})

    topology = DynatraceClient(URL, "t", transport=reply(handler)).get_service_topology("api")
    assert (topology.upstream, topology.downstream) == (["web"], ["db"])


def test_selector_input_is_escaped() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.params["entitySelector"])
        return httpx.Response(200, json={"entities": []})

    DynatraceClient(URL, "t", transport=reply(handler)).get_service_topology('a"),type("HOST')
    assert seen == ['type("SERVICE"),entityName.equals("a~"),type(~"HOST")']


def test_oncall_without_a_schedule() -> None:
    entry = {"user": {"summary": "A"}, "schedule": None, "escalation_level": 2}
    client = PagerDutyClient(
        "t", transport=reply(lambda r: httpx.Response(200, json={"oncalls": [entry]}))
    )
    assert client.get_oncall()[0].schedule == ""
