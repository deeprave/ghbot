from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import pytest
from click.testing import CliRunner

from ghbot.__main__ import cli
from ghbot.since import parse_since


def parse_sydney(value, *, now=None):
    return parse_since(value, now=now, timezone=ZoneInfo("Australia/Sydney"))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("this week", "2026-03-29T13:00:00+00:00"),
        ("week to date", "2026-03-29T13:00:00+00:00"),
        ("last week", "2026-03-22T13:00:00+00:00"),
        ("this month", "2026-03-31T13:00:00+00:00"),
        ("month to date", "2026-03-31T13:00:00+00:00"),
        ("last month", "2026-02-28T13:00:00+00:00"),
        ("this year", "2025-12-31T13:00:00+00:00"),
        ("year to date", "2025-12-31T13:00:00+00:00"),
        ("last year", "2024-12-31T13:00:00+00:00"),
    ],
)
def test_calendar_expressions_use_local_boundaries(value, expected):
    assert (
        parse_sydney(value, now=datetime(2026, 4, 2, 1, tzinfo=UTC)).isoformat()
        == expected
    )


def test_rolling_periods_clamp_and_use_target_date_offset():
    now = datetime(2026, 3, 30, 23, tzinfo=UTC)  # 31 March, 10:00 local
    assert parse_sydney("1 month", now=now) == datetime(2026, 2, 27, 23, tzinfo=UTC)
    assert parse_sydney("1 year", now=now) == datetime(2025, 3, 30, 23, tzinfo=UTC)
    assert parse_sydney("2 weeks", now=now) == datetime(2026, 3, 16, 23, tzinfo=UTC)
    assert parse_sydney(
        "6 months", now=datetime(2026, 7, 31, 0, tzinfo=UTC)
    ) == datetime(2026, 1, 30, 23, tzinfo=UTC)
    assert parse_sydney("1 year", now=datetime(2024, 2, 29, 1, tzinfo=UTC)) == datetime(
        2023, 2, 28, 1, tzinfo=UTC
    )
    assert parse_sydney("2026-07-01") == datetime(2026, 6, 30, 14, tzinfo=UTC)
    assert parse_sydney("20260701") == datetime(2026, 6, 30, 14, tzinfo=UTC)
    assert parse_sydney("2026-01-01T12:00:00") == datetime(2026, 1, 1, 1, tzinfo=UTC)
    assert parse_sydney("20260101T120000+0000") == datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert parse_sydney("20260101 120000+0000") == datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert parse_sydney("2026-01-01T120000+0000") == datetime(
        2026, 1, 1, 12, tzinfo=UTC
    )


@pytest.mark.parametrize(
    "value", ["yesterday", "0 days", "-1 weeks", "last friday", "31-12-2026"]
)
def test_unsupported_expressions_are_rejected(value):
    with pytest.raises(ValueError):
        parse_since(value)


@pytest.mark.parametrize(
    ("arguments", "target"),
    [
        (["activity", "--since", "year to date"], "ghbot.modes.activity.run_mode"),
        (["combo", "--since", "year to date"], "ghbot.combo.run_combo"),
        (["activity", "settings", "--since", "year to date"], "ghbot.multi.run_combo"),
    ],
)
def test_since_is_resolved_before_running_reports(arguments, target):
    report = MagicMock(exit_code=0, render=MagicMock(return_value="report\n"))
    with (
        patch(target, new=AsyncMock(return_value=report)) as run,
        patch(
            "ghbot.modes.activity.parse_since",
            side_effect=lambda value: parse_since(
                value,
                now=datetime(2026, 4, 2, 1, tzinfo=UTC),
                timezone=ZoneInfo("Australia/Sydney"),
            ),
        ),
    ):
        result = CliRunner().invoke(cli, arguments)
    assert result.exit_code == 0, result.output
    options = run.await_args.args[2]
    since = (options.get("activity") or options)["since"]
    assert since == "2025-12-31T13:00:00Z"
