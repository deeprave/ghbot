"""Tests for activity-mode command ownership and initial option routing."""

import json
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from click.testing import CliRunner

from ghbot.modes.activity import (
    MODE,
    ActivityCollectionReport,
    ActivityOptions,
    ActivityRepoProcessor,
    _activity_window_start,
    _is_bot_account,
    _metric_total,
    _parse_since,
    activity,
)
from ghbot.processor import RepoProcessor, RepoResult, record_unavailable


def test_activity_mode_owns_processor_and_reportable_collection():
    assert MODE.name == "activity"
    assert MODE.combine_key == "040"
    assert isinstance(ActivityRepoProcessor("acme", "api", None, None), RepoProcessor)
    assert isinstance(MODE.new_collection({}), ActivityCollectionReport)


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        (
            [],
            {"format": "plain", "since": None, "stale_days": 30, "depth": 100},
        ),
        (
            [
                "--table",
                "--since",
                "2026-01-02T03:04:05Z",
                "--stale-days",
                "7",
                "--depth",
                "0",
            ],
            {
                "format": "table",
                "since": "2026-01-02T03:04:05Z",
                "stale_days": 7,
                "depth": 0,
            },
        ),
    ],
)
def test_activity_command_routes_options_to_runner(arguments, expected):
    collection = MagicMock()
    collection.render.return_value = "report\n"
    with (
        patch(
            "ghbot.modes.activity.run_mode", new=AsyncMock(return_value=collection)
        ) as run_mode,
        patch("ghbot.modes.activity.write_report") as write_report,
    ):
        result = CliRunner().invoke(activity, arguments, obj={"cfg": {}})

    assert result.exit_code == 0
    assert run_mode.await_args.args[2] == expected
    write_report.assert_called_once_with("report\n", None)


@pytest.mark.parametrize("arguments", [["--stale-days", "0"], ["--depth", "-1"]])
def test_activity_command_rejects_invalid_numeric_options(arguments):
    result = CliRunner().invoke(activity, arguments, obj={"cfg": {}})

    assert result.exit_code != 0
    assert "invalid" in result.output.lower()


def test_parse_since_normalises_an_iso_instant_and_defaults_to_thirty_days():
    now = datetime(2026, 11, 29, 2, 0, tzinfo=UTC)

    assert _parse_since("2026-01-02T03:04:05Z") == datetime(
        2026, 1, 2, 3, 4, 5, tzinfo=UTC
    )
    assert _activity_window_start(None, now) == now - timedelta(days=30)


@pytest.mark.parametrize("value", ["yesterday", "2026-01-02", "2026-01-02T03:04:05"])
def test_parse_since_rejects_non_iso_or_naive_timestamps(value):
    with pytest.raises(ValueError, match="ISO-8601"):
        _parse_since(value)


@pytest.mark.parametrize(
    ("account", "expected"),
    [
        ({"login": "dependabot[bot]", "type": "Bot"}, True),
        ({"login": "release-helper[bot]", "type": "User"}, True),
        ({"login": "octocat", "type": "User"}, False),
        ({"login": "automation", "type": "Bot"}, True),
        ({"login": None, "type": "User"}, False),
    ],
)
def test_bot_account_detection_uses_github_type_and_bot_login_suffix(account, expected):
    assert _is_bot_account(account) is expected


def test_metric_total_returns_none_when_any_repository_metric_is_unavailable():
    assert _metric_total([1, 2, 3]) == 6
    assert _metric_total([1, None, 3]) is None


def test_activity_options_normalise_untyped_command_values():
    options = ActivityOptions.from_mapping(
        {"since": "2026-01-02T03:04:05Z", "stale_days": 7, "depth": 0}
    )

    assert options.since == datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    assert options.stale_days == 7
    assert options.depth is None


def test_activity_command_rejects_invalid_since_before_running_a_scan():
    result = CliRunner().invoke(activity, ["--since", "yesterday"], obj={"cfg": {}})

    assert result.exit_code != 0
    assert "ISO-8601" in result.output


def test_activity_collection_renders_plain_table_and_json_with_unavailability():
    result = RepoResult(owner="acme", repo="api", status="partial")
    result.results.update(
        {
            "default_branch_last_commit_at": None,
            "default_branch_commit_count": 12,
            "any_branch_last_commit_at": "2026-11-22T01:02:03Z",
            "latest_release": {
                "tag": "v1.0.0",
                "published_at": "2026-11-01T00:00:00Z",
            },
            "latest_merged_pull_request": {
                "number": 4,
                "url": "https://example.test/pull/4",
                "merged_at": "2026-11-10T00:00:00Z",
            },
            "unique_contributors": 1,
            "pull_requests": {"opened": 4, "merged": 1, "closed_without_merge": 1},
            "open_pull_requests": {
                "count": 2,
                "oldest_created_at": "2026-09-01T00:00:00Z",
            },
            "stale_pull_requests": {
                "count": 1,
                "oldest_updated_at": "2026-10-01T00:00:00Z",
            },
            "issues": {
                "enabled": True,
                "opened": 3,
                "closed": 2,
                "open_count": 1,
                "oldest_open_created_at": "2026-10-01T00:00:00Z",
            },
            "dependabot_pull_requests": {
                "open": 1,
                "merged": 1,
                "ignored": 1,
                "oldest_open_created_at": "2026-09-01T00:00:00Z",
                "latest_merged_at": "2026-11-10T00:00:00Z",
                "latest_closed_without_merge_at": "2026-11-12T00:00:00Z",
            },
            "dependabot_abandonment_notice": {
                "number": 5,
                "url": "https://example.test/pull/5",
                "updated_at": "2026-11-01T00:00:00Z",
            },
            "workflow": {
                "latest_conclusion": "success",
                "latest_attempt": None,
                "success_rate": 0.7,
                "success_count": 7,
                "failure_count": 3,
                "activity_success_count": 7,
                "last_success_at": "2026-11-28T02:30:51Z",
                "last_failure_at": "2026-11-28T02:19:09Z",
                "failure_workflows": [
                    {
                        "name": "Dependabot Auto-Merge",
                        "count": 3,
                        "last_failure_at": "2026-11-28T02:19:09Z",
                    }
                ],
                "failure_branches": {
                    "default_branch": {
                        "count": 1,
                        "last_failure_at": "2026-11-28T02:19:09Z",
                        "workflows": [],
                    },
                    "non_default_branches": {
                        "count": 2,
                        "last_failure_at": "2026-11-28T02:11:15Z",
                        "workflows": [
                            {
                                "name": "Dependabot Auto-Merge",
                                "count": 2,
                                "last_failure_at": "2026-11-28T02:11:15Z",
                            }
                        ],
                    },
                    "unknown_branch": {
                        "count": 0,
                        "last_failure_at": None,
                        "workflows": [],
                    },
                },
            },
        }
    )
    record_unavailable(result, "default_branch_last_commit_at", reason="forbidden")
    report = ActivityCollectionReport([result])

    document = report.document()

    assert document["summary"]["repos_scanned"] == 1
    assert "unique_contributors" not in document["summary"]
    assert document["repositories"][0]["repository"] == "acme/api"
    assert "acme/api" in report.render("plain")
    assert "N/A (forbidden)" in report.render("plain")
    assert "Latest release: v1.0.0" in report.render("plain")
    assert "v1.0.0 (2026-11-01T00:00:00Z)" in report.render("plain")
    assert "Latest merged pull request: #4" in report.render("plain")
    assert "Issues: opened 3, closed 2, open 1" in report.render("plain")
    assert "Open pull requests: 2; oldest 2026-09-01T00:00:00Z" in report.render(
        "plain"
    )
    assert (
        "Stale pull requests: 1; oldest activity 2026-10-01T00:00:00Z"
        in report.render("plain")
    )
    assert "oldest open 2026-10-01T00:00:00Z" in report.render("plain")
    assert (
        "Dependabot pull requests: open 1, merged 1, ignored 1; "
        "oldest open 2026-09-01T00:00:00Z; latest merged 2026-11-10T00:00:00Z; "
        "latest closed 2026-11-12T00:00:00Z"
    ) in report.render("plain")
    assert "Dependabot abandonment notice: #5" in report.render("plain")
    assert (
        "Workflow health:\n"
        "    Success:\n"
        "      Rate: 70%\n"
        "      Count: 7\n"
        "      Last: 2026-11-28T02:30:51Z\n"
        "    Failures (activity period):\n"
        "      Rate: 30%\n"
        "      Count: 3\n"
        "      Last: 2026-11-28T02:19:09Z\n"
        "      By workflow:\n"
        "        Dependabot Auto-Merge: 3; last 2026-11-28T02:19:09Z"
        "\n    Failures by branch:"
        "\n      Default branch: 1; last 2026-11-28T02:19:09Z"
        "\n      Non-default branches: 2; last 2026-11-28T02:11:15Z"
        "\n        Dependabot Auto-Merge: 2; last 2026-11-28T02:11:15Z"
        "\n      Unknown branch: 0; last none"
    ) in report.render("plain")
    assert "{'latest_conclusion'" not in report.render("plain")
    table = report.render("table")
    assert "|Success rate|Last success|Last failure|" in table
    assert "|70%|2026-11-28T02:30:51Z|2026-11-28T02:19:09Z|" in table
    assert json.loads(report.render("json")) == document


def test_activity_plain_output_shows_clean_branch_categories():
    result = RepoResult(owner="acme", repo="api")
    result.results["workflow"] = {
        "latest_conclusion": "success",
        "latest_attempt": None,
        "success_rate": 1.0,
        "success_count": 4,
        "failure_count": 0,
        "activity_success_count": 4,
        "last_success_at": "2026-11-28T02:30:51Z",
        "last_failure_at": None,
        "failure_workflows": [],
        "failure_branches": {
            "default_branch": {
                "count": 0,
                "last_failure_at": None,
                "workflows": [],
            },
            "non_default_branches": {
                "count": 0,
                "last_failure_at": None,
                "workflows": [],
            },
            "unknown_branch": {
                "count": 0,
                "last_failure_at": None,
                "workflows": [],
            },
        },
    }

    plain = ActivityCollectionReport([result]).render("plain")

    assert "    Success:" in plain
    assert "Failures (activity period):" not in plain
    assert "    Failures by branch:" in plain
    assert "      Default branch: 0; last none" in plain
    assert "      Non-default branches: 0; last none" in plain
    assert "      Unknown branch: 0; last none" in plain
