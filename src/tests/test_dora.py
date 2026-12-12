# ai-generated: 100% - Codex wrote black-box tests for the DORA endpoints and published edge cases
import pytest

from test_api import CREATED, action, create, request

START = "2026-09-01T00:00:00Z"
END = "2026-09-02T00:00:00Z"
EARLY = "2026-09-01T01:00:00Z"
LATE = "2026-09-01T03:00:00Z"


def metrics(*events):
    return request("/dora/metrics", method="POST", body={"window": {"from": START, "to": END}, "events": list(events)})


def commit(sha, *, at=EARLY, branch="main", reverts=None):
    return {
        "event_id": f"commit-{sha}", "type": "commit", "at": at, "sha": sha, "branch": branch,
        "reverts": reverts, "change_id": None if reverts else f"change-{sha}",
    }


def deployment(id_, *, at=LATE, shas=(), outcome="success", environment="production", unplanned=False, cause=None):
    return {
        "event_id": f"deployment-{id_}", "type": "deployment", "at": at, "deployment_id": id_,
        "environment": environment, "outcome": outcome, "commits": list(shas),
        "unplanned": unplanned, "caused_by": cause,
    }


def incident(id_, phase, at, *deployments):
    return {
        "event_id": f"incident-{id_}-{phase}", "type": "incident", "at": at,
        "incident_id": id_, "phase": phase, "deployments": list(deployments),
    }


def test_empty_window_metrics():
    status, result = metrics()
    assert status == 200 and result["deployment_frequency_per_day"] == 0
    for metric in ("change_fail_rate", "deployment_rework_rate", "change_lead_time_seconds_p50",
                   "failed_deployment_recovery_time_seconds_p50"):
        assert result[metric] is None


def test_scope_and_half_open_window():
    c = commit("a", at="2026-08-31T23:00:00Z")
    events = (c, deployment("start", at=START, shas=("a",)), deployment("end", at=END),
              deployment("staging", environment="staging"))
    status, result = metrics(*events)
    assert status == 200 and result["counts"]["deployments"] == 1
    assert result["change_lead_time_seconds_p50"] == 3600
    assert metrics(*reversed(events)) == (status, result)


def test_duplicate_uses_first_occurrence():
    event = deployment("a")
    assert metrics(event, {"event_id": event["event_id"], "type": "malformed"}) == metrics(event)


@pytest.mark.parametrize("event", [
    commit("dangling", reverts="missing"),
    commit("cycle", reverts="cycle"),
    deployment("broken", shas=("missing",)),
    deployment("invalid-cause", unplanned=True, cause="missing"),
    incident("unopened", "resolved", EARLY),
    incident("unknown-deployment", "opened", EARLY, "missing"),
])
def test_invalid_references(event):
    status, result = metrics(event)
    assert status in {400, 422} and "error" in result


def test_reverts_and_clock_skew():
    events = (commit("root"), commit("r1", reverts="root"), commit("r2", at=LATE, reverts="r1", branch="hotfix"),
              deployment("ship", at="2026-09-01T02:00:00Z", shas=("r2",)), deployment("later", shas=("r2",)))
    status, result = metrics(*events)
    assert status == 200
    assert result["anomalies"]["negative_lead_time_pairs"] == 1
    assert result["anomalies"]["revert_chains_collapsed"] == 2
    assert result["anomalies"]["commits_never_on_main"] == 1
    assert result["counts"]["lead_time_pairs"] == 1 and result["change_lead_time_seconds_p50"] == 0
    assert result["ground_truth"] == {"changes_delivered": 1, "true_change_lead_time_seconds_p50": 3600}


def test_median_rounds_half_up_after_calculating():
    c1 = commit("a", at="2026-09-01T00:00:00.800Z")
    c2 = commit("b", at="2026-09-01T00:00:01.100Z")
    status, result = metrics(c1, c2, deployment("ship", at="2026-09-01T00:00:01.450Z", shas=("a", "b")))
    assert status == 200 and result["change_lead_time_seconds_p50"] == 1


def test_cover_tie_and_recovery_past_window():
    events = (
        deployment("first", at=EARLY, outcome="failure"),
        deployment("second", at=LATE, outcome="failure", unplanned=True, cause="a"),
        deployment("open", at=EARLY, outcome="failure"),
        incident("b", "opened", LATE, "first", "open"),
        incident("a", "opened", LATE, "first", "second"),
        incident("a", "resolved", END, "first", "second"),
    )
    status, result = metrics(*events)
    assert status == 200
    assert result["failed_deployment_recovery_time_seconds_p50"] == 79200
    assert result["counts"]["open_failures"] == 1 and result["counts"]["recovered_failures"] == 2
    assert result["change_fail_rate"] == 1 and result["deployment_rework_rate"] == 0.333333
    assert result["anomalies"]["overlapping_incident_pairs"] == 1


def test_ticket_events_are_ordered_and_include_only_recorded_phases():
    _, first = create()
    _, second = create()
    assert action(first, "ack", "2026-10-14T10:01:00Z")[0] == 200
    assert action(first, "start", "2026-10-14T10:02:00Z")[0] == 200
    status, result = request("/dora/ticket-events")
    own = [event for event in result if event["ticket_id"] in {first["id"], second["id"]}]
    assert status == 200
    assert [(event["at"], event["ticket_id"]) for event in own] == sorted(
        [(CREATED, first["id"]), (CREATED, second["id"]), ("2026-10-14T10:01:00Z", first["id"])]
    )
    assert [(event["phase"], event["state"]) for event in own] == [
        ("created", "new"), ("created", "new"), ("acknowledged", "acknowledged"),
    ]
