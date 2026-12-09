"""Tests for SecurityRepoProcessor."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from ghbot.errors import (
    GitHubApiError,
    GitHubForbiddenError,
    GitHubNotFoundError,
    GitHubPrimaryRateLimitError,
    GitHubSecondaryRateLimitError,
)
from ghbot.modes.security import (
    SecurityRepoProcessor,
    _security_feature_not_enabled_message,
)
from ghbot.processor import FeedbackEvent, RepoProcessor


class RecordingMonitor:
    def __init__(self) -> None:
        self.events: list[FeedbackEvent] = []

    async def send_event(self, event: FeedbackEvent) -> None:
        self.events.append(event)


async def _aiter(*items):
    for item in items:
        yield item


def _pr(
    *,
    login="dependabot[bot]",
    sha="sha",
    draft=False,
    mergeable=True,
    **extra,
):
    return {
        "user": {"login": login},
        "head": {"sha": sha},
        "draft": draft,
        "mergeable": mergeable,
        **extra,
    }


@asynccontextmanager
async def _passthrough(gh):
    yield


def _make_gh(
    dependabot=3,
    code_scanning=2,
    secret_scanning=1,
    dependabot_items=None,
    code_scanning_items=None,
    prs=None,
    status_state="success",
    check_runs=None,
):
    """gh mock where each security endpoint returns the given number of items."""
    gh = MagicMock()
    prs = [] if prs is None else prs
    check_runs = [] if check_runs is None else check_runs
    dependabot_items = (
        [{"created_at": "2026-01-01T00:00:00Z"}] * dependabot
        if dependabot_items is None
        else dependabot_items
    )
    code_scanning_items = (
        [{}] * code_scanning if code_scanning_items is None else code_scanning_items
    )

    def _getiter(url, *, url_vars=None):
        if "/pulls?state=open" in url:
            return _aiter(*prs)
        if "/dependabot/alerts" in url:
            return _aiter(*dependabot_items)
        if "code-scanning" in url:
            return _aiter(*code_scanning_items)
        if "secret-scanning" in url:
            return _aiter(*[{}] * secret_scanning)
        return _aiter()

    async def _getitem(url, *, url_vars=None):
        if url.endswith("/status"):
            return {"state": status_state, "statuses": []}
        if url.endswith("/check-runs"):
            return {"check_runs": check_runs}
        return {}

    gh.getiter = MagicMock(side_effect=_getiter)
    gh.getitem = AsyncMock(side_effect=_getitem)
    return gh


def _make_processor(gh=None, monitor=None):
    gh = gh or _make_gh()
    monitor = monitor or RecordingMonitor()
    return SecurityRepoProcessor(
        owner="acme", repo="widgets", gh=gh, monitor=monitor
    ), monitor


# ---------------------------------------------------------------------------
# Constructor
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorConstructor:
    def test_empty_owner_raises(self):
        with pytest.raises(ValueError, match="owner"):
            SecurityRepoProcessor(
                owner="", repo="widgets", gh=MagicMock(), monitor=RecordingMonitor()
            )

    def test_empty_repo_raises(self):
        with pytest.raises(ValueError, match="repo"):
            SecurityRepoProcessor(
                owner="acme", repo="", gh=MagicMock(), monitor=RecordingMonitor()
            )

    def test_isinstance_repo_processor(self):
        processor, _ = _make_processor()
        assert isinstance(processor, RepoProcessor)

    def test_owner_and_repo_properties(self):
        processor, _ = _make_processor()
        assert processor.owner == "acme"
        assert processor.repo == "widgets"


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorHappyPath:
    @pytest.mark.anyio
    async def test_run_returns_success_status(self):
        processor, _ = _make_processor()
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.status == "success"

    @pytest.mark.anyio
    async def test_run_stores_counts(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=3,
                code_scanning=2,
                secret_scanning=1,
                prs=[_pr(), _pr(login="human")],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_alerts"] == 3
        assert result.results["code_scanning_alerts"] == 2
        assert result.results["secret_scanning_alerts"] == 1
        assert result.results["dependabot_open_pull_requests"] == 1
        assert result.results["dependabot_ready_pull_requests"] == 1

    @pytest.mark.anyio
    async def test_run_stores_dependabot_severity_breakdown(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot_items=[
                    {
                        "security_advisory": {"severity": "critical"},
                        "created_at": "2026-09-01T00:00:00Z",
                    },
                    {
                        "security_advisory": {"severity": "high"},
                        "created_at": "2026-10-01T00:00:00Z",
                    },
                    {
                        "security_advisory": {"severity": "moderate"},
                        "created_at": "2026-08-01T00:00:00Z",
                    },
                    {
                        "security_advisory": {"severity": "unexpected"},
                        "created_at": "2026-07-01T00:00:00Z",
                    },
                    {"created_at": "2026-06-01T00:00:00Z"},
                ]
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_alerts"] == 5
        assert result.results["dependabot_alerts_by_severity"] == {
            "critical": 1,
            "high": 1,
            "medium": 1,
            "low": 0,
            "other": 2,
        }
        assert result.results["oldest_dependabot_alert_created_at_by_severity"] == {
            "critical": "2026-09-01T00:00:00Z",
            "high": "2026-10-01T00:00:00Z",
            "medium": "2026-08-01T00:00:00Z",
            "low": None,
            "other": "2026-06-01T00:00:00Z",
        }

    @pytest.mark.anyio
    @pytest.mark.parametrize("alert", [{}, {"created_at": "not-a-timestamp"}])
    async def test_malformed_dependabot_alert_timestamp_is_recoverably_unavailable(
        self, alert
    ):
        processor, _ = _make_processor(_make_gh(dependabot_items=[alert]))

        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()

        assert result.status == "partial"
        assert result.results["dependabot_alerts"] is None
        assert result.results["dependabot_alerts_by_severity"] is None
        assert result.results["oldest_dependabot_alert_created_at_by_severity"] is None
        assert result.unavailable["dependabot_alerts"].reason == "error"

    @pytest.mark.anyio
    async def test_run_stores_code_scanning_severity_breakdown(self):
        processor, _ = _make_processor(
            _make_gh(
                code_scanning_items=[
                    {"rule": {"security_severity_level": "high"}},
                    {"rule": {"severity": "error"}},
                    {"rule": {"severity": "warning"}},
                    {"rule": {"severity": "note"}},
                    {"rule": {"security_severity_level": "unexpected"}},
                    {"rule": {}},
                ]
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["code_scanning_alerts"] == 6
        assert result.results["code_scanning_alerts_by_security_severity"] == {
            "critical": 0,
            "high": 1,
            "medium": 0,
            "low": 0,
            "other": 1,
        }
        assert result.results["code_scanning_alerts_by_rule_severity"] == {
            "error": 1,
            "warning": 1,
            "note": 1,
            "other": 1,
        }

    @pytest.mark.anyio
    async def test_run_counts_every_alert_yielded_by_the_paginated_listing(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot_items=[
                    {
                        "security_advisory": {"severity": "low"},
                        "created_at": "2026-01-01T00:00:00Z",
                    },
                    {
                        "security_advisory": {"severity": "medium"},
                        "created_at": "2026-01-01T00:00:00Z",
                    },
                    {
                        "security_advisory": {"severity": "high"},
                        "created_at": "2026-01-01T00:00:00Z",
                    },
                ]
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()

        assert result.results["dependabot_alerts"] == 3
        assert result.results["dependabot_alerts_by_severity"] == {
            "critical": 0,
            "high": 1,
            "medium": 1,
            "low": 1,
            "other": 0,
        }

    @pytest.mark.anyio
    async def test_run_returns_correct_owner_and_repo(self):
        processor, _ = _make_processor()
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.owner == "acme"
        assert result.repo == "widgets"

    @pytest.mark.anyio
    async def test_run_no_errors(self):
        processor, _ = _make_processor()
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.errors == []

    @pytest.mark.anyio
    async def test_run_emits_found_alerts_and_dependabot_pr_counts(self):
        processor, monitor = _make_processor(
            _make_gh(
                dependabot=3,
                code_scanning=2,
                secret_scanning=1,
                prs=[_pr(), _pr()],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        info_events = [e for e in monitor.events if e.severity == "info"]
        assert [e.message for e in info_events] == ["found alerts 6, dependabot PRs 2"]

    @pytest.mark.anyio
    async def test_run_emits_only_dependabot_pr_count_when_no_alerts(self):
        processor, monitor = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr(), _pr()],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        info_events = [e for e in monitor.events if e.severity == "info"]
        assert [e.message for e in info_events] == ["found dependabot PRs 2"]

    @pytest.mark.anyio
    async def test_run_emits_only_alert_count_when_no_dependabot_prs(self):
        processor, monitor = _make_processor(
            _make_gh(dependabot=3, code_scanning=2, secret_scanning=1)
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        info_events = [e for e in monitor.events if e.severity == "info"]
        assert [e.message for e in info_events] == ["found alerts 6"]

    @pytest.mark.anyio
    async def test_run_does_not_emit_processing_started(self):
        processor, monitor = _make_processor()
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        assert all(e.message != "processing started" for e in monitor.events)

    @pytest.mark.anyio
    async def test_run_with_zero_issues_emits_no_repository_events(self):
        processor, monitor = _make_processor(
            _make_gh(dependabot=0, code_scanning=0, secret_scanning=0)
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert monitor.events == []
        assert result.results["code_scanning_alerts_by_security_severity"] == {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "other": 0,
        }
        assert result.results["code_scanning_alerts_by_rule_severity"] == {
            "error": 0,
            "warning": 0,
            "note": 0,
            "other": 0,
        }

    @pytest.mark.anyio
    async def test_run_counts_only_dependabot_open_pull_requests(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[
                    _pr(login="dependabot[bot]", sha="dep-1"),
                    _pr(login="human", sha="human-1"),
                    _pr(login="dependabot[bot]", sha="dep-2"),
                ],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_open_pull_requests"] == 2

    @pytest.mark.anyio
    async def test_run_counts_unsuffixed_dependabot_open_pull_requests(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr(login="dependabot", sha="dep-1")],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_open_pull_requests"] == 1

    @pytest.mark.anyio
    @pytest.mark.parametrize("user", [None, "dependabot"])
    async def test_run_ignores_non_mapping_dependabot_users(self, user):
        pull_request = _pr()
        pull_request["user"] = user
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[pull_request],
            )
        )

        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()

        assert result.status == "success"
        assert result.results["dependabot_open_pull_requests"] == 0
        assert result.results["dependabot_ready_pull_requests"] == 0

    @pytest.mark.anyio
    async def test_run_requests_only_open_pull_requests(self):
        gh = _make_gh(prs=[_pr()])
        processor, _ = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        assert any(
            call.args[0] == "/repos/{owner}/{repo}/pulls?state=open"
            for call in gh.getiter.call_args_list
        )

    @pytest.mark.anyio
    async def test_run_counts_ready_dependabot_pull_requests(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr()],
                status_state="success",
                check_runs=[
                    {"status": "completed", "conclusion": "success"},
                    {"status": "completed", "conclusion": "neutral"},
                    {"status": "completed", "conclusion": "skipped"},
                ],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 1

    @pytest.mark.anyio
    async def test_no_statuses_and_no_check_runs_counts_as_ready(self):
        # Req 2.9: a mergeable, non-draft PR with no reported status contexts and
        # no check runs is ready. GitHub reports an empty combined status as
        # state="success"; an empty check-runs list is vacuously passing.
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr()],
                status_state="success",
                check_runs=[],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 1

    @pytest.mark.parametrize("state", ["failure", "error", "pending", "unknown"])
    @pytest.mark.anyio
    async def test_non_success_status_prevents_ready_count(self, state):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr()],
                status_state=state,
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 0

    @pytest.mark.parametrize(
        "check_run",
        [
            {"status": "queued", "conclusion": None},
            {"status": "in_progress", "conclusion": None},
            {"status": "completed", "conclusion": "failure"},
            {"status": "completed", "conclusion": "cancelled"},
            {"status": "completed", "conclusion": "timed_out"},
            {"status": "completed", "conclusion": "action_required"},
        ],
    )
    @pytest.mark.anyio
    async def test_blocking_check_run_prevents_ready_count(self, check_run):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr()],
                status_state="success",
                check_runs=[check_run],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 0

    @pytest.mark.anyio
    async def test_draft_pull_request_prevents_ready_count(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr(draft=True)],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 0

    @pytest.mark.anyio
    async def test_unmergeable_pull_request_prevents_ready_count(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr(mergeable=False)],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 0

    @pytest.mark.anyio
    async def test_approval_state_does_not_prevent_ready_count(self):
        processor, _ = _make_processor(
            _make_gh(
                dependabot=0,
                code_scanning=0,
                secret_scanning=0,
                prs=[_pr(requested_reviewers=[{"login": "maintainer"}])],
            )
        )
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_ready_pull_requests"] == 1


# ---------------------------------------------------------------------------
# 403/404 — unavailable endpoints
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorNotFound:
    def _make_gh_with_not_found(self, fail_fragment: str):
        gh = MagicMock()

        def _getiter(url, *, url_vars=None):
            if fail_fragment in url:

                async def _fail():
                    raise GitHubNotFoundError("not found")
                    yield

                return _fail()
            if "dependabot" in url:
                return _aiter(*[{"created_at": "2026-01-01T00:00:00Z"}] * 2)
            if "code-scanning" in url:
                return _aiter(*[{}] * 1)
            if "secret-scanning" in url:
                return _aiter(*[{}] * 1)
            return _aiter()

        gh.getiter = MagicMock(side_effect=_getiter)
        return gh

    @pytest.mark.anyio
    async def test_dependabot_not_found_sets_none(self):
        gh = self._make_gh_with_not_found("dependabot")
        processor, _monitor = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_alerts"] is None
        assert result.results["dependabot_alerts_by_severity"] is None
        assert result.errors == []
        assert result.status == "success"
        assert result.unavailable["dependabot_alerts"].reason == "not_found"

    @pytest.mark.anyio
    async def test_dependabot_not_found_emits_debug_event(self):
        gh = self._make_gh_with_not_found("dependabot")
        processor, monitor = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            await processor.run()
        debug_events = [
            e
            for e in monitor.events
            if e.severity == "debug" and "dependabot" in e.message.lower()
        ]
        assert len(debug_events) >= 1

    @pytest.mark.anyio
    async def test_code_scanning_not_found_sets_none(self):
        gh = self._make_gh_with_not_found("code-scanning")
        processor, _monitor = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["code_scanning_alerts"] is None
        assert result.results["code_scanning_alerts_by_security_severity"] is None
        assert result.results["code_scanning_alerts_by_rule_severity"] is None
        assert result.errors == []

    @pytest.mark.anyio
    async def test_secret_scanning_not_found_sets_none(self):
        gh = self._make_gh_with_not_found("secret-scanning")
        processor, _monitor = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["secret_scanning_alerts"] is None
        assert result.errors == []

    @pytest.mark.anyio
    async def test_pull_requests_not_found_sets_pr_counts_none(self):
        gh = self._make_gh_with_not_found("/pulls")
        processor, _ = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_open_pull_requests"] is None
        assert result.results["dependabot_ready_pull_requests"] is None
        assert result.errors == []


# ---------------------------------------------------------------------------
# GitHubApiError — partial result
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorApiError:
    def _make_gh_with_api_error(self, fail_fragment: str):
        gh = MagicMock()

        def _getiter(url, *, url_vars=None):
            if fail_fragment in url:

                async def _fail():
                    raise GitHubApiError("api error")
                    yield

                return _fail()
            if "dependabot" in url:
                return _aiter(*[{"created_at": "2026-01-01T00:00:00Z"}] * 2)
            if "code-scanning" in url:
                return _aiter(*[{}] * 1)
            if "secret-scanning" in url:
                return _aiter(*[{}] * 1)
            return _aiter()

        gh.getiter = MagicMock(side_effect=_getiter)
        return gh

    @pytest.mark.anyio
    async def test_api_error_sets_none_and_partial(self):
        gh = self._make_gh_with_api_error("dependabot")
        processor, _ = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.results["dependabot_alerts"] is None
        assert result.results["dependabot_alerts_by_severity"] is None
        assert result.status == "partial"
        assert len(result.errors) == 1
        assert result.unavailable["dependabot_alerts"].reason == "error"
        assert result.unavailable["dependabot_alerts"].message == "api error"


@pytest.mark.anyio
async def test_forbidden_alert_metric_is_quiet_unavailable_data():
    gh = _make_gh()

    def _getiter(url, *, url_vars=None):
        if "dependabot" in url:

            async def _fail():
                raise GitHubForbiddenError("Resource not accessible by integration")
                yield

            return _fail()
        return _aiter()

    gh.getiter = MagicMock(side_effect=_getiter)
    processor, monitor = _make_processor(gh)
    with patch("ghbot.modes.security.github_api_call", _passthrough):
        result = await processor.run()

    assert result.results["dependabot_alerts"] is None
    assert "dependabot_alerts_by_severity" not in result.results
    assert result.unavailable["dependabot_alerts"].reason == "forbidden"
    assert result.status == "success"
    assert result.errors == []
    assert any(
        event.severity == "debug"
        and event.message == "dependabot alerts are not accessible"
        for event in monitor.events
    )


@pytest.mark.anyio
async def test_advanced_security_disabled_metric_is_marked_disabled():
    gh = _make_gh()

    def _getiter(url, *, url_vars=None):
        if "code-scanning" in url:

            async def _fail():
                raise GitHubForbiddenError(
                    "Advanced Security must be enabled for this repository"
                )
                yield

            return _fail()
        return _aiter()

    gh.getiter = MagicMock(side_effect=_getiter)
    processor, monitor = _make_processor(gh)
    with patch("ghbot.modes.security.github_api_call", _passthrough):
        result = await processor.run()

    assert result.results["code_scanning_alerts"] is None
    assert "code_scanning_alerts_by_security_severity" not in result.results
    assert "code_scanning_alerts_by_rule_severity" not in result.results
    assert result.unavailable["code_scanning_alerts"].reason == "disabled"
    assert (
        result.unavailable["code_scanning_alerts"].message
        == "Advanced Security must be enabled for this repository"
    )
    assert (
        _security_feature_not_enabled_message(
            "code_scanning_alerts",
            GitHubForbiddenError(
                "Advanced Security must be enabled for this repository"
            ),
        )
        == "Code Security is not enabled for this repository."
    )
    assert (
        _security_feature_not_enabled_message(
            "secret_scanning_alerts",
            GitHubForbiddenError("Secret scanning is disabled for this repository"),
        )
        == "Secret scanning is not enabled for this repository."
    )
    assert (
        _security_feature_not_enabled_message(
            "code_scanning_alerts",
            GitHubForbiddenError("Code Security must be enabled for this repository"),
        )
        == "Code Security is not enabled for this repository."
    )
    assert any(
        event.message == "Code Security is not enabled for this repository."
        and event.severity == "debug"
        for event in monitor.events
    )
    assert result.status == "success"
    assert result.errors == []


@pytest.mark.anyio
async def test_dependabot_alerts_disabled_metric_is_marked_disabled():
    gh = _make_gh()

    def _getiter(url, *, url_vars=None):
        if "dependabot" in url:

            async def _fail():
                raise GitHubNotFoundError(
                    "Advanced Security must be enabled for this repository"
                )
                yield

            return _fail()
        return _aiter()

    gh.getiter = MagicMock(side_effect=_getiter)
    processor, _ = _make_processor(gh)
    with patch("ghbot.modes.security.github_api_call", _passthrough):
        result = await processor.run()

    assert result.results["dependabot_alerts"] is None
    assert "dependabot_alerts_by_severity" not in result.results
    assert result.unavailable["dependabot_alerts"].reason == "disabled"
    assert result.status == "success"
    assert result.errors == []


@pytest.mark.anyio
async def test_pull_request_api_error_sets_none_and_partial():
    gh = TestSecurityRepoProcessorApiError()._make_gh_with_api_error("/pulls")
    processor, _ = _make_processor(gh)
    with patch("ghbot.modes.security.github_api_call", _passthrough):
        result = await processor.run()
    assert result.results["dependabot_open_pull_requests"] is None
    assert result.results["dependabot_ready_pull_requests"] is None
    assert result.status == "partial"
    assert len(result.errors) == 1


@pytest.mark.anyio
async def test_readiness_api_error_excludes_pr_and_sets_partial():
    gh = _make_gh(
        dependabot=0,
        code_scanning=0,
        secret_scanning=0,
        prs=[_pr()],
    )
    gh.getitem = AsyncMock(side_effect=GitHubApiError("api error"))
    processor, _ = _make_processor(gh)
    with patch("ghbot.modes.security.github_api_call", _passthrough):
        result = await processor.run()
    assert result.results["dependabot_open_pull_requests"] == 1
    assert result.results["dependabot_ready_pull_requests"] == 0
    assert result.status == "partial"
    assert len(result.errors) == 1


# ---------------------------------------------------------------------------
# FatalError propagation
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorFatalErrors:
    @pytest.mark.anyio
    async def test_primary_rate_limit_reraises(self):
        gh = MagicMock()

        async def _fail():
            raise GitHubPrimaryRateLimitError("rate limited")
            yield

        gh.getiter = MagicMock(return_value=_fail())
        processor, _ = _make_processor(gh)
        with (
            patch("ghbot.modes.security.github_api_call", _passthrough),
            pytest.raises(GitHubPrimaryRateLimitError),
        ):
            await processor.run()

    @pytest.mark.anyio
    async def test_secondary_rate_limit_reraises(self):
        gh = MagicMock()

        async def _fail():
            raise GitHubSecondaryRateLimitError("secondary rate limit")
            yield

        gh.getiter = MagicMock(return_value=_fail())
        processor, _ = _make_processor(gh)
        with (
            patch("ghbot.modes.security.github_api_call", _passthrough),
            pytest.raises(GitHubSecondaryRateLimitError),
        ):
            await processor.run()


# ---------------------------------------------------------------------------
# Unexpected exception containment
# ---------------------------------------------------------------------------


class TestSecurityRepoProcessorUnexpectedException:
    @pytest.mark.anyio
    async def test_unexpected_exception_sets_failed(self):
        gh = MagicMock()

        async def _fail():
            raise RuntimeError("something broke")
            yield

        gh.getiter = MagicMock(return_value=_fail())
        processor, _ = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()
        assert result.status == "failed"
        assert len(result.errors) == 1

    @pytest.mark.anyio
    async def test_unexpected_exception_returns_result_not_raises(self):
        gh = MagicMock()

        async def _fail():
            raise RuntimeError("something broke")
            yield

        gh.getiter = MagicMock(return_value=_fail())
        processor, _ = _make_processor(gh)
        with patch("ghbot.modes.security.github_api_call", _passthrough):
            result = await processor.run()  # must not raise
        assert result is not None
