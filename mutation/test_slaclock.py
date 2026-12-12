# ai-generated: 100% - Codex wrote contract tests for the course's SLA arithmetic.
from datetime import datetime, timedelta
from itertools import product

import pytest

from slaclock import (
    add_business_minutes,
    business_minutes_between,
    escalation_tier,
    is_business_time,
    parse_duration,
    priority_of,
    sla_state,
    targets,
)


@pytest.mark.parametrize("vip", [False, True])
def test_priority_matrix(vip):
    normal = [["P1", "P2", "P3"], ["P2", "P3", "P4"], ["P3", "P4", "P4"]]
    preferred = [["P1", "P2", "P2"], ["P2", "P2", "P2"], ["P2", "P2", "P2"]]
    for impact, urgency in product(range(1, 4), repeat=2):
        assert priority_of(impact, urgency, vip) == (preferred if vip else normal)[impact - 1][urgency - 1]


@pytest.mark.parametrize("invalid", [0, 4, -1, 2.0, True, False, "1", None])
def test_priority_rejects_bad_types_and_bounds(invalid):
    with pytest.raises(ValueError):
        priority_of(invalid, 2)
    with pytest.raises(ValueError):
        priority_of(2, invalid)


def test_targets_and_escalation():
    assert [targets(priority) for priority in ["P1", "P2", "P3", "P4"]] == [
        (15, 240), (60, 480), (240, 1440), (480, 4320)
    ]
    tiers = {
        "P1": (1, 2, 3, 3), "P2": (1, 2, 2, 3),
        "P3": (0, 1, 1, 2), "P4": (0, 1, 1, 2),
    }
    for priority, expected in tiers.items():
        for breached, reopens in product([False, True], [0, 1, 2, 3]):
            assert escalation_tier(priority, breached, reopens) == expected[2 * breached + (reopens >= 2)]
    for invalid in ("p1", " P1", "P5", ""):
        with pytest.raises(ValueError):
            targets(invalid)
        with pytest.raises(ValueError):
            escalation_tier(invalid, False, 0)
    with pytest.raises(ValueError):
        escalation_tier("P4", True, -1)


@pytest.mark.parametrize(("elapsed", "target", "state"), [
    (0, 1, "ok"), (11, 15, "ok"), (12, 15, "warning"), (14, 20, "ok"),
    (15, 20, "warning"), (20, 20, "warning"), (21, 20, "breached"),
])
def test_sla_boundaries(elapsed, target, state):
    assert sla_state(elapsed, target) == state


@pytest.mark.parametrize(("elapsed", "target"), [(-1, 1), (0, 0), (1, -1)])
def test_sla_rejects_invalid_input(elapsed, target):
    with pytest.raises(ValueError):
        sla_state(elapsed, target)


@pytest.mark.parametrize(("date", "expected"), [
    ("2026-02-02T07:59:59", False), ("2026-02-02T08:00", True),
    ("2026-02-06T15:59:59.999", True), ("2026-02-06T16:00", False),
    ("2026-02-07T12:00", False), ("2026-02-08T12:00", False),
])
def test_business_time(date, expected):
    assert is_business_time(datetime.fromisoformat(date)) is expected


@pytest.mark.parametrize(("start", "minutes", "due"), [
    ("2026-02-06T07:59:59", 0, "2026-02-06T08:00"),
    ("2026-02-06T15:58:37.222", 0, "2026-02-06T15:58"),
    ("2026-02-06T15:59:59", 1, "2026-02-06T16:00"),
    ("2026-02-06T15:59:59", 2, "2026-02-09T08:01"),
    ("2026-02-06T16:00", 0, "2026-02-09T08:00"),
    ("2026-02-08T10:00", 0, "2026-02-09T08:00"),
    ("2026-02-08T10:00", 480, "2026-02-09T16:00"),
    ("2026-02-09T07:00", 961, "2026-02-11T08:01"),
])
def test_due_date_and_paused_clock(start, minutes, due):
    start = datetime.fromisoformat(start)
    due = datetime.fromisoformat(due)
    assert add_business_minutes(start, minutes) == due
    assert business_minutes_between(start, due) == minutes


def test_between_clips_each_window():
    for start, end, expected in [
        ("2026-02-06T15:58:59.999", "2026-02-09T08:03:00.002", 5),
        ("2026-02-07T10:00", "2026-02-08T15:00", 0),
        ("2026-02-09T08:00:59", "2026-02-09T08:00:02", 0),
        ("2026-02-09T07:00", "2026-02-10T18:00", 960),
        ("2026-02-09T17:00", "2026-02-10T07:00", 0),
    ]:
        assert business_minutes_between(datetime.fromisoformat(start), datetime.fromisoformat(end)) == expected


def test_calendar_span_limits():
    monday = datetime(2026, 2, 2, 8)
    last_day = monday + timedelta(days=366)
    assert business_minutes_between(monday, last_day) == 262 * 480
    assert add_business_minutes(monday, 262 * 480 + 480) == last_day.replace(hour=16)
    with pytest.raises(ValueError):
        add_business_minutes(monday, 263 * 480 + 1)
    with pytest.raises(ValueError):
        add_business_minutes(monday, -1)
    with pytest.raises(ValueError):
        business_minutes_between(monday, last_day + timedelta(days=1))
    with pytest.raises(ValueError):
        business_minutes_between(monday, monday - timedelta(minutes=1))


@pytest.mark.parametrize(("value", "minutes"), [
    (" 90m\n", 90), ("4h", 240), ("1h59m", 119), ("2d", 2880),
    ("1d4h", 1680), ("1d0h5m", 1445), ("0h60m", 60), ("0d0h60m", 60),
    ("01h05m", 65), ("25h", 1500),
])
def test_parse_duration(value, minutes):
    assert parse_duration(value) == minutes


@pytest.mark.parametrize("value", [
    "", "0m", "0d0h0m", "1.5h", "30m1h", "-5m", "1 h",
    "1h60m", "1d60m", "1H", "1m1m", "1h 2m", "x1h", "1hm",
])
def test_parse_duration_rejects_invalid_forms(value):
    with pytest.raises(ValueError):
        parse_duration(value)
