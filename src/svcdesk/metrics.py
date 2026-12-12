# ai-generated: 100% - Codex implemented the Lab 2 event model and delivery metrics
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, TypeAdapter

from .clock import parse_instant, utc_text


def parse_timestamp(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Expected an RFC 3339 timestamp string")
    try:
        return parse_instant(value)
    except OverflowError as exc:
        raise ValueError("Timestamp is outside the supported range") from exc


Instant = Annotated[datetime, BeforeValidator(parse_timestamp)]
EventID = Annotated[str, Field(strict=True, min_length=1, max_length=64)]
Identifier = Annotated[str, Field(strict=True, min_length=1)]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True)


class EventHeader(StrictModel):
    event_id: EventID


class Commit(EventHeader):
    type: Literal["commit"]
    at: Instant
    sha: Identifier
    branch: str
    change_id: Identifier | None
    reverts: Identifier | None


class Deployment(EventHeader):
    type: Literal["deployment"]
    at: Instant
    deployment_id: Identifier
    environment: str
    outcome: Literal["success", "failure"]
    commits: list[Identifier]
    unplanned: bool
    caused_by: Identifier | None


class IncidentEvent(EventHeader):
    type: Literal["incident"]
    at: Instant
    incident_id: Identifier
    phase: Literal["opened", "resolved"]
    deployments: list[Identifier]


EVENT = TypeAdapter(Annotated[Commit | Deployment | IncidentEvent, Field(discriminator="type")])


class Window(StrictModel):
    start: Instant = Field(alias="from")
    end: Instant = Field(alias="to")


class MetricsRequest(StrictModel):
    window: Window
    events: list[dict]


def parse_events(raw: list[dict]) -> tuple[dict[str, Commit], list[Deployment], dict[str, dict[str, IncidentEvent]]]:
    seen = set()
    commits = {}
    deployments = []
    incidents = defaultdict(dict)
    for row in raw:
        identifier = EventHeader.model_validate(row).event_id
        if identifier in seen:
            continue
        seen.add(identifier)
        event = EVENT.validate_python(row)
        if isinstance(event, Commit):
            if event.sha in commits or (event.reverts is None) != (event.change_id is not None):
                raise ValueError("Commits must have unique shas and exactly one of change_id or reverts")
            commits[event.sha] = event
        elif isinstance(event, Deployment):
            deployments.append(event)
        else:
            phases = incidents[event.incident_id]
            if event.phase in phases:
                raise ValueError("An incident may have at most one event of each phase")
            phases[event.phase] = event

    deployment_ids = {deployment.deployment_id for deployment in deployments}
    for deployment in deployments:
        if any(sha not in commits for sha in deployment.commits):
            raise ValueError("Deployment references an unknown commit")
        if deployment.caused_by is not None and deployment.caused_by not in incidents:
            raise ValueError("Deployment references an unknown incident")
    for phases in incidents.values():
        if "opened" not in phases:
            raise ValueError("A resolved incident must have an opening event")
        if any(dep not in deployment_ids for event in phases.values() for dep in event.deployments):
            raise ValueError("Incident references an unknown deployment")
    return commits, deployments, incidents


def resolve_changes(commits: dict[str, Commit]) -> tuple[dict[str, str], dict[str, datetime]]:
    identities: dict[str, str] = {}
    initial_times: dict[str, datetime] = {}
    for sha, commit in commits.items():
        cursor = sha
        chain = set()
        while cursor not in identities:
            if cursor in chain or cursor not in commits:
                raise ValueError("A revert must resolve to an existing change without cycles")
            current = commits[cursor]
            if current.reverts is None:
                identities[cursor] = current.change_id
                break
            chain.add(cursor)
            cursor = current.reverts
        change = identities[cursor]
        for revert_sha in chain:
            identities[revert_sha] = change
        initial_times[change] = min(commit.at, initial_times.get(change, commit.at))
    return identities, initial_times


def seconds(duration: timedelta) -> Decimal:
    whole_seconds = duration.days * 86400 + duration.seconds
    return Decimal(whole_seconds) + Decimal(duration.microseconds).scaleb(-6)


def median_seconds(durations: list[Decimal]) -> int | None:
    if not durations:
        return None
    ordered = sorted(durations)
    middle = len(ordered) // 2
    value = ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def ratio(numerator: int | Decimal, denominator: int | Decimal) -> float | None:
    if denominator == 0:
        return None
    value = Decimal(numerator) / Decimal(denominator)
    return float(value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))


def recovery_metrics(failures: list[Deployment], incidents: dict[str, dict[str, IncidentEvent]], end: datetime):
    covered = {}
    intervals = []
    ordered = sorted(incidents.items(), key=lambda item: (item[1]["opened"].at, item[0].encode("utf-8")))
    for _, phases in ordered:
        opened = phases["opened"]
        resolved = phases.get("resolved")
        intervals.append((opened.at, end if resolved is None else resolved.at))
        for event in phases.values():
            for deployment_id in event.deployments:
                covered.setdefault(deployment_id, resolved)
    recoveries = []
    for failure in failures:
        resolved = covered.get(failure.deployment_id)
        if resolved is not None:
            recoveries.append(max(Decimal(0), seconds(resolved.at - failure.at)))
    overlaps = sum(a_start < b_end and b_start < a_end for (a_start, a_end), (b_start, b_end) in combinations(intervals, 2))
    return recoveries, overlaps


def calculate_metrics(request: MetricsRequest) -> dict:
    start, end = request.window.start, request.window.end
    if end <= start:
        raise ValueError("window.to must be later than window.from")
    commits, deployments, incidents = parse_events(request.events)
    identities, changes = resolve_changes(commits)
    scoped = sorted(
        (dep for dep in deployments if dep.environment == "production" and start <= dep.at < end),
        key=lambda dep: dep.at,
    )
    failures = [dep for dep in scoped if dep.outcome == "failure"]
    rework = sum(dep.unplanned and dep.caused_by is not None for dep in scoped)
    shipped_at = {}
    delivered_at = {}
    for dep in scoped:
        if dep.outcome == "success":
            for sha in dep.commits:
                shipped_at.setdefault(sha, dep.at)
                delivered_at.setdefault(identities[sha], dep.at)
    leads = [seconds(at - commits[sha].at) for sha, at in shipped_at.items()]
    true_leads = [max(Decimal(0), seconds(at - changes[change])) for change, at in delivered_at.items()]
    recoveries, overlaps = recovery_metrics(failures, incidents, end)
    return {
        "spec_version": "1.0.0",
        "window": {"from": utc_text(start), "to": utc_text(end)},
        "deployment_frequency_per_day": ratio(len(scoped) * 86400, seconds(end - start)),
        "change_lead_time_seconds_p50": median_seconds([max(Decimal(0), lead) for lead in leads]),
        "failed_deployment_recovery_time_seconds_p50": median_seconds(recoveries),
        "change_fail_rate": ratio(len(failures), len(scoped)),
        "deployment_rework_rate": ratio(rework, len(scoped)),
        "counts": {
            "deployments": len(scoped),
            "successful_deployments": len(scoped) - len(failures),
            "failed_deployments": len(failures),
            "recovered_failures": len(recoveries),
            "open_failures": len(failures) - len(recoveries),
            "rework_deployments": rework,
            "lead_time_pairs": len(leads),
            "changes": len(changes),
        },
        "anomalies": {
            "negative_lead_time_pairs": sum(lead < 0 for lead in leads),
            "deployments_without_commits": sum(not dep.commits for dep in scoped),
            "commits_never_on_main": len({sha for dep in scoped for sha in dep.commits if commits[sha].branch != "main"}),
            "revert_chains_collapsed": sum(commit.reverts is not None for commit in commits.values()),
            "overlapping_incident_pairs": overlaps,
        },
        "ground_truth": {
            "changes_delivered": len(delivered_at),
            "true_change_lead_time_seconds_p50": median_seconds(true_leads),
        },
    }
