# ai-generated: 100% - Codex wrote black-box tests from the Lab 1 contract
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

BASE = os.environ.get("SVCDESK_URL", "http://svcdesk:8080")
CREATED = "2026-10-14T10:00:00Z"


def request(path, *, method="GET", clock=CREATED, body=None):
    headers = {"X-Test-Clock": clock, "Content-Type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    try:
        response = urlopen(Request(f"{BASE}{path}", data=data, headers=headers, method=method), timeout=5)
    except HTTPError as exc:
        response = exc
    with response:
        assert response.headers.get_content_type() == "application/json"
        return response.status, json.load(response)


def create(clock=CREATED, **fields):
    return request("/tickets", method="POST", clock=clock, body={
        "title": "Shared printer unavailable",
        "reporter": {"name": "Test reporter"},
        "impact": 1,
        "urgency": 1,
        **fields,
    })


def action(ticket, name, clock=CREATED):
    return request(f"/tickets/{ticket['id']}/{name}", method="POST", clock=clock)


def resolve(ticket):
    for name in ("ack", "start", "resolve"):
        assert action(ticket, name)[0] == 200


def test_health():
    assert request("/health") == (200, {"status": "ok", "service": "svcdesk"})


def test_unknown_ticket():
    status, body = request("/tickets/nonexistent")
    assert status == 404 and "error" in body


@pytest.mark.parametrize("fields", [{"title": ""}, {"impact": "1"}, {"urgency": True}, {"reporter": {}}])
def test_validation(fields):
    status, body = create(**fields)
    assert status in {400, 422} and "error" in body


def test_clock_requires_an_offset():
    assert create(clock="2026-10-14T10:00:00")[0] in {400, 422}


def test_creation_ignores_owned_fields_and_persists_values():
    status, ticket = create(id="client", state="closed", priority="P4", related_to="earlier")
    assert status == 201
    assert (ticket["state"], ticket["priority"], ticket["related_to"]) == ("new", "P1", "earlier")
    assert ticket["id"] != "client"
    assert request(f"/tickets/{ticket['id']}") == (200, ticket)


def test_combined_filters():
    _, included = create()
    _, excluded = create(impact=3)
    status, tickets = request("/tickets?state=new&priority=P1")
    identifiers = {item["id"] for item in tickets}
    assert status == 200 and included["id"] in identifiers and excluded["id"] not in identifiers


def test_vip_floor():
    status, ticket = create(impact=3, urgency=3, reporter={"name": "Test reporter", "vip": True})
    assert status == 201 and ticket["priority"] == "P2"


@pytest.mark.parametrize(
    "clock, impact, urgency, ack_due, resolve_due",
    [
        ("2026-10-16T15:00:00Z", 1, 1, "2026-10-16T15:15:00Z", "2026-10-16T19:00:00Z"),
        ("2026-10-17T10:00:00Z", 1, 2, "2026-10-19T07:00:00Z", "2026-10-19T14:00:00Z"),
        ("2026-10-23T13:00:00Z", 2, 2, "2026-10-26T10:00:00Z", "2026-10-28T14:00:00Z"),
    ],
)
def test_sla_instants(clock, impact, urgency, ack_due, resolve_due):
    status, ticket = create(clock=clock, impact=impact, urgency=urgency)
    assert status == 201
    assert ticket["sla"] == {"ack_due_at": ack_due, "resolve_due_at": resolve_due}


def test_resolve_requires_start():
    _, ticket = create()
    assert action(ticket, "ack")[0] == 200
    assert action(ticket, "resolve")[0] == 409


def test_reopen_at_boundary_preserves_due_and_restarts_observation():
    _, ticket = create()
    resolve(ticket)
    status, reopened = action(ticket, "reopen", "2026-10-21T10:00:00Z")
    assert status == 200 and reopened["state"] == "in_progress"
    assert reopened["resolved_at"] is None and reopened["sla"] == ticket["sla"]
    _, sla = request(f"/tickets/{ticket['id']}/sla", clock="2026-10-21T10:00:00Z")
    assert sla["resolve_breached"] and not sla["ack_breached"]


def test_reopen_after_boundary_is_rejected():
    _, ticket = create()
    resolve(ticket)
    assert action(ticket, "reopen", "2026-10-21T10:00:01Z")[0] == 409


def test_closed_ticket_stays_closed():
    _, ticket = create()
    resolve(ticket)
    assert action(ticket, "close")[0] == 200
    assert action(ticket, "reopen")[0] == 409


def test_pause_and_ack_breach_boundary():
    _, ticket = create(clock="2026-10-16T13:30:00Z", impact=2, urgency=2)
    path = f"/tickets/{ticket['id']}/sla"
    assert request(path, clock="2026-10-17T10:00:00Z")[1]["paused"]
    assert not request(path, clock="2026-10-19T09:30:00Z")[1]["ack_breached"]
    assert request(path, clock="2026-10-19T09:30:01Z")[1]["ack_breached"]
