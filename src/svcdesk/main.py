# ai-generated: 100% - Codex implemented the ticket API, validation and SQLite storage
import json
import os
import sqlite3
from contextlib import asynccontextmanager, closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import httpx
from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr
from starlette.exceptions import HTTPException

from .clock import breached, deadlines, in_business_window, parse_instant, utc_text
from .metrics import MetricsRequest, calculate_metrics
from .observability import REGISTRY, RequestMetrics

DATABASE = Path(os.environ.get("SVCDESK_DB", "svcdesk.db"))
KB_INDEX_URL = os.environ.get("KB_INDEX_URL", "http://kb-index:8080").rstrip("/")
PRIORITY_MATRIX = (("P1", "P2", "P3"), ("P2", "P3", "P4"), ("P3", "P4", "P4"))
TRANSITIONS = {
    "ack": ("new", "acknowledged", "acknowledged_at"),
    "start": ("acknowledged", "in_progress", None),
    "resolve": ("in_progress", "resolved", "resolved_at"),
    "close": ("resolved", "closed", "closed_at"),
    "reopen": ("resolved", "in_progress", None),
}


class Reporter(BaseModel):
    name: Annotated[StrictStr, Field(min_length=1, max_length=100)]
    email: StrictStr | None = None
    vip: StrictBool = False


class NewTicket(BaseModel):
    title: Annotated[StrictStr, Field(min_length=1, max_length=200)]
    description: Annotated[StrictStr, Field(max_length=4000)] = ""
    reporter: Reporter
    impact: Annotated[StrictInt, Field(ge=1, le=3)]
    urgency: Annotated[StrictInt, Field(ge=1, le=3)]
    related_to: StrictStr | None = None


@contextmanager
def database():
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        yield connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with database() as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    async with httpx.AsyncClient(timeout=3.0, trust_env=False) as upstream:
        app.state.kb_index = upstream
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
app.add_middleware(RequestMetrics)


def error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, {"code": code, "message": message})


@app.exception_handler(HTTPException)
async def http_error(_request: Request, exc: HTTPException):
    detail = exc.detail
    if not isinstance(detail, dict):
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
        detail = {"code": code, "message": str(detail)}
    return JSONResponse({"error": detail}, status_code=exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(part) for part in first["loc"])
    return JSONResponse({"error": {"code": "validation", "message": f"{field}: {first['msg']}"}}, status_code=422)


def request_time(request: Request) -> datetime:
    header = request.headers.get("X-Test-Clock")
    if header is not None and os.environ.get("SVCDESK_TEST_CLOCK", "").lower() in {"1", "true"}:
        try:
            return parse_instant(header)
        except (ValueError, OverflowError) as exc:
            raise error(422, "validation", "X-Test-Clock must be an RFC 3339 instant with an offset") from exc
    return datetime.now(UTC)


RequestTime = Annotated[datetime, Depends(request_time)]


def load_ticket(connection: sqlite3.Connection, ticket_id: str) -> dict:
    row = connection.execute("SELECT payload FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if row is None:
        raise error(404, "not_found", "Ticket not found")
    return json.loads(row[0])


@app.get("/health")
def health(_now: RequestTime):
    return {"status": "ok", "service": "svcdesk"}


@app.get("/metrics", include_in_schema=False)
def request_metrics():
    return Response(generate_latest(REGISTRY), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.get("/kb/search")
async def search_kb(request: Request, q: Annotated[str, Query(min_length=1, max_length=200)]):
    try:
        response = await request.app.state.kb_index.get(f"{KB_INDEX_URL}/search", params={"q": q})
        if response.status_code != 200:
            raise error(502, "upstream_unavailable", "The knowledge index is unavailable")
        return {"query": q, "hits": response.json()["hits"]}
    except (httpx.RequestError, ValueError, TypeError, KeyError) as exc:
        raise error(502, "upstream_unavailable", "The knowledge index is unavailable") from exc


@app.post("/tickets", status_code=201)
def create_ticket(body: NewTicket, now: RequestTime):
    priority = PRIORITY_MATRIX[body.impact - 1][body.urgency - 1]
    if body.reporter.vip and priority in {"P3", "P4"}:
        priority = "P2"
    ticket = {
        **body.model_dump(),
        "id": str(uuid4()),
        "priority": priority,
        "state": "new",
        "created_at": utc_text(now),
        "acknowledged_at": None,
        "resolved_at": None,
        "closed_at": None,
        "sla": deadlines(priority, now),
    }
    with database() as connection:
        connection.execute("INSERT INTO tickets (id, payload) VALUES (?, ?)", (ticket["id"], json.dumps(ticket)))
    return ticket


def all_tickets() -> list[dict]:
    with database() as connection:
        return [json.loads(payload) for (payload,) in connection.execute("SELECT payload FROM tickets")]


@app.get("/tickets")
def list_tickets(_now: RequestTime, state: str | None = None, priority: str | None = None):
    return [
        ticket for ticket in all_tickets()
        if (state is None or ticket["state"] == state)
        and (priority is None or ticket["priority"] == priority)
    ]


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: str, _now: RequestTime):
    with database() as connection:
        return load_ticket(connection, ticket_id)


@app.get("/tickets/{ticket_id}/sla")
def ticket_sla(ticket_id: str, now: RequestTime):
    with database() as connection:
        ticket = load_ticket(connection, ticket_id)
    sla = ticket["sla"]
    return {
        **sla,
        "priority": ticket["priority"],
        "ack_breached": breached(ticket["acknowledged_at"], sla["ack_due_at"], now),
        "resolve_breached": breached(ticket["resolved_at"], sla["resolve_due_at"], now),
        "paused": ticket["priority"] != "P1"
        and ticket["state"] not in {"resolved", "closed"}
        and not in_business_window(now),
    }


@app.post("/tickets/{ticket_id}/{action}")
def transition(ticket_id: str, action: str, now: RequestTime):
    rule = TRANSITIONS.get(action)
    if rule is None:
        raise error(404, "not_found", "Unknown ticket action")
    required_state, next_state, event_field = rule
    with database() as connection:
        # Acquire the write lock before reading so concurrent actions cannot apply the same transition twice.
        connection.execute("BEGIN IMMEDIATE")
        ticket = load_ticket(connection, ticket_id)
        if action == "reopen" and ticket["state"] == "closed":
            raise error(409, "ticket_closed", "Create a related ticket to continue work on a closed ticket")
        if ticket["state"] != required_state:
            raise error(409, "invalid_transition", f"Cannot {action} a ticket in state {ticket['state']}")
        if action == "reopen":
            if now > parse_instant(ticket["resolved_at"]) + timedelta(days=7):
                raise error(409, "reopen_window_expired", "The seven-day reopen window has ended")
            ticket.update(resolved_at=None, closed_at=None)
        if event_field is not None:
            ticket[event_field] = utc_text(now)
        ticket["state"] = next_state
        connection.execute("UPDATE tickets SET payload = ? WHERE id = ?", (json.dumps(ticket), ticket_id))
    return ticket


@app.post("/dora/metrics")
def dora_metrics(body: MetricsRequest):
    try:
        return calculate_metrics(body)
    except ValueError as exc:
        raise error(422, "validation", str(exc)) from exc


@app.get("/dora/ticket-events")
def dora_ticket_events():
    phases = (
        ("created_at", "created", "new"),
        ("acknowledged_at", "acknowledged", "acknowledged"),
        ("resolved_at", "resolved", "resolved"),
        ("closed_at", "closed", "closed"),
    )
    events = [
        {"ticket_id": ticket["id"], "at": ticket[field], "phase": phase, "priority": ticket["priority"], "state": state}
        for ticket in all_tickets()
        for field, phase, state in phases
        if ticket.get(field) is not None
    ]
    return sorted(events, key=lambda event: (parse_instant(event["at"]), event["ticket_id"]))
