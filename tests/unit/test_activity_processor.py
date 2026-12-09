"""Processor-level activity collection behaviour."""

from contextlib import asynccontextmanager

import pytest

from ghbot.errors import GitHubGraphQLPartialDataError
from ghbot.modes.activity import (
    ActivityRepoProcessor,
    _latest_record,
    _oldest_record,
    _pull_request_record,
)


class Monitor:
    def __init__(self) -> None:
        self.events = []

    async def send_event(self, event) -> None:
        self.events.append(event)


@asynccontextmanager
async def _passthrough(_gh):
    yield


class ActivityGitHub:
    async def graphql(self, query: str, **variables):
        if "ActivityCore" in query:
            return {
                "repository": {
                    "defaultBranchRef": {
                        "name": "main",
                        "target": {
                            "committedDate": "2026-11-20T01:02:03Z",
                            "history": {"totalCount": 12},
                        },
                    },
                    "latestRelease": {
                        "tagName": "v1.0.0",
                        "publishedAt": "2026-11-01T00:00:00Z",
                    },
                    "hasIssuesEnabled": True,
                    "openIssues": {
                        "totalCount": 2,
                        "nodes": [{"createdAt": "2026-10-01T00:00:00Z"}],
                    },
                    "closedIssues": {"totalCount": 5},
                }
            }
        if "ActivityBranches" in query:
            assert variables["after"] is None
            return {
                "repository": {
                    "refs": {
                        "nodes": [
                            {"target": {"committedDate": "2026-11-20T01:02:03Z"}},
                            {"target": {"committedDate": "2026-11-22T01:02:03Z"}},
                        ],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    }
                }
            }
        if "ActivityPullRequests" in query:
            assert "states: [OPEN, CLOSED, MERGED]" in query
            return {
                "repository": {
                    "pullRequests": {
                        "nodes": [],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    }
                }
            }
        raise AssertionError(query)

    def getiter(self, url: str, *, url_vars=None, iterable_key=None):
        async def entries():
            if url.endswith("/contributors"):
                yield {"login": "octocat", "type": "User"}
                yield {"login": "dependabot[bot]", "type": "Bot"}
                yield {"login": "helper[bot]", "type": "User"}

        return entries()


@pytest.mark.anyio
async def test_collects_core_branch_contributor_and_issue_activity(monkeypatch):
    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", ActivityGitHub(), Monitor()
    ).run()

    assert result.status == "success"
    assert result.results["default_branch_last_commit_at"] == "2026-11-20T01:02:03Z"
    assert result.results["default_branch_commit_count"] == 12
    assert result.results["any_branch_last_commit_at"] == "2026-11-22T01:02:03Z"
    assert result.results["latest_release"] == {
        "tag": "v1.0.0",
        "published_at": "2026-11-01T00:00:00Z",
    }
    assert result.results["unique_contributors"] == 1
    assert result.results["issues"] == {
        "enabled": True,
        "opened": 7,
        "closed": 5,
        "open_count": 2,
        "oldest_open_created_at": "2026-10-01T00:00:00Z",
    }


@pytest.mark.anyio
async def test_collects_paginated_pull_request_lifecycle_and_stale_metrics(monkeypatch):
    class PullRequestGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityPullRequests" not in query:
                return await super().graphql(query, **variables)
            assert "closedAt" in query
            if variables["after"] is None:
                return {
                    "repository": {
                        "pullRequests": {
                            "nodes": [
                                {
                                    "number": 1,
                                    "state": "OPEN",
                                    "author": {"login": "dependabot"},
                                    "createdAt": "2026-09-01T00:00:00Z",
                                    "updatedAt": "2026-10-01T00:00:00Z",
                                    "mergedAt": None,
                                    "closedAt": None,
                                    "url": "https://example.test/pull/1",
                                },
                                {
                                    "number": 2,
                                    "state": "OPEN",
                                    "author": {"login": "octocat"},
                                    "createdAt": "2026-11-01T00:00:00Z",
                                    "updatedAt": "2026-11-25T00:00:00Z",
                                    "mergedAt": None,
                                    "closedAt": None,
                                    "url": "https://example.test/pull/2",
                                },
                            ],
                            "pageInfo": {"hasNextPage": True, "endCursor": "page-2"},
                        }
                    }
                }
            return {
                "repository": {
                    "pullRequests": {
                        "nodes": [
                            {
                                "number": 3,
                                "state": "MERGED",
                                "author": {"login": "dependabot[bot]"},
                                "createdAt": "2026-08-01T00:00:00Z",
                                "updatedAt": "2026-08-02T00:00:00Z",
                                "mergedAt": "2026-08-02T00:00:00Z",
                                "closedAt": "2026-08-02T00:00:00Z",
                                "url": "https://example.test/pull/3",
                            },
                            {
                                "number": 4,
                                "state": "CLOSED",
                                "author": {"login": "dependabot"},
                                "createdAt": "2026-07-01T00:00:00Z",
                                "updatedAt": "2026-07-03T00:00:00Z",
                                "mergedAt": None,
                                "closedAt": "2026-07-03T00:00:00Z",
                                "url": "https://example.test/pull/4",
                            },
                        ],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    }
                }
            }

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", PullRequestGitHub(), Monitor(), {"stale_days": 30}
    ).run()

    assert result.results["pull_requests"] == {
        "opened": 4,
        "merged": 1,
        "closed_without_merge": 1,
    }
    assert result.results["open_pull_requests"] == {
        "count": 2,
        "oldest_created_at": "2026-09-01T00:00:00Z",
    }
    assert result.results["stale_pull_requests"] == {
        "count": 1,
        "oldest_updated_at": "2026-10-01T00:00:00Z",
    }
    assert result.results["latest_merged_pull_request"] == {
        "number": 3,
        "url": "https://example.test/pull/3",
        "merged_at": "2026-08-02T00:00:00Z",
    }
    assert result.results["dependabot_pull_requests"] == {
        "open": 1,
        "merged": 1,
        "ignored": 1,
        "oldest_open_created_at": "2026-09-01T00:00:00Z",
        "latest_merged_at": "2026-08-02T00:00:00Z",
        "latest_closed_without_merge_at": "2026-07-03T00:00:00Z",
    }


def test_dependabot_lifecycle_timestamp_selection_normalises_mixed_offsets():
    older = _pull_request_record(
        {
            "number": 1,
            "state": "OPEN",
            "author": {"login": "dependabot"},
            "createdAt": "2026-09-01T00:00:00+10:00",
            "updatedAt": "2026-09-01T00:00:00+10:00",
            "mergedAt": None,
            "closedAt": None,
            "url": "https://example.test/pull/1",
        }
    )
    newer = _pull_request_record(
        {
            "number": 2,
            "state": "OPEN",
            "author": {"login": "dependabot"},
            "createdAt": "2026-08-31T15:00:00Z",
            "updatedAt": "2026-08-31T15:00:00Z",
            "mergedAt": None,
            "closedAt": None,
            "url": "https://example.test/pull/2",
        }
    )
    earlier_merge = _pull_request_record(
        {
            "number": 3,
            "state": "MERGED",
            "author": {"login": "dependabot"},
            "createdAt": "2026-08-01T00:00:00Z",
            "updatedAt": "2026-08-01T00:00:00Z",
            "mergedAt": "2026-08-02T00:00:00+10:00",
            "closedAt": "2026-08-02T00:00:00+10:00",
            "url": "https://example.test/pull/3",
        }
    )
    later_merge = _pull_request_record(
        {
            "number": 4,
            "state": "MERGED",
            "author": {"login": "dependabot"},
            "createdAt": "2026-08-01T00:00:00Z",
            "updatedAt": "2026-08-01T00:00:00Z",
            "mergedAt": "2026-08-01T15:00:00Z",
            "closedAt": "2026-08-01T15:00:00Z",
            "url": "https://example.test/pull/4",
        }
    )

    assert _oldest_record([older, newer], "created_at")["created_at"] == (
        "2026-08-31T14:00:00Z"
    )
    assert _latest_record([earlier_merge, later_merge], "merged_at")["merged_at"] == (
        "2026-08-01T15:00:00Z"
    )


@pytest.mark.anyio
async def test_repeated_pull_request_cursor_marks_only_pr_metrics_unavailable(
    monkeypatch,
):
    class RepeatedCursorGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityPullRequests" not in query:
                return await super().graphql(query, **variables)
            return {
                "repository": {
                    "pullRequests": {
                        "nodes": [],
                        "pageInfo": {"hasNextPage": True, "endCursor": "again"},
                    }
                }
            }

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", RepeatedCursorGitHub(), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["pull_requests"] is None
    assert result.results["unique_contributors"] == 1
    assert result.results["dependabot_abandonment_notice"] is None
    assert result.unavailable["dependabot_abandonment_notice"].reason == "error"


@pytest.mark.anyio
async def test_dependabot_abandonment_probe_retains_only_safe_pr_metadata(monkeypatch):
    class NoticeGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityPullRequests" in query:
                return {
                    "repository": {
                        "pullRequests": {
                            "nodes": [
                                {
                                    "number": 9,
                                    "state": "OPEN",
                                    "author": {"login": "dependabot"},
                                    "createdAt": "2026-11-01T00:00:00Z",
                                    "updatedAt": "2026-11-20T00:00:00Z",
                                    "mergedAt": None,
                                    "url": "https://example.test/pull/9",
                                }
                            ],
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                        }
                    }
                }
            if "ActivityDependabotComments" in query:
                assert variables["number"] == 9
                assert variables["last"] == 100
                return {
                    "repository": {
                        "pullRequest": {
                            "comments": {
                                "nodes": [
                                    {
                                        "author": {"login": "dependabot"},
                                        "body": "Dependabot has stopped checking this repository because it is inactive.",
                                    }
                                ],
                                "pageInfo": {
                                    "hasPreviousPage": False,
                                    "startCursor": None,
                                },
                            }
                        }
                    }
                }
            return await super().graphql(query, **variables)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor("acme", "api", NoticeGitHub(), Monitor()).run()

    assert result.results["dependabot_abandonment_notice"] == {
        "number": 9,
        "url": "https://example.test/pull/9",
        "updated_at": "2026-11-20T00:00:00Z",
    }
    assert "inactive" not in repr(result.results)


@pytest.mark.anyio
async def test_depth_zero_follows_all_dependabot_comment_pages(monkeypatch):
    class UnlimitedCommentsGitHub:
        def __init__(self) -> None:
            self.before_values = []

        async def graphql(self, _query: str, **variables):
            self.before_values.append(variables["before"])
            if variables["before"] is None:
                return {
                    "repository": {
                        "pullRequest": {
                            "comments": {
                                "nodes": [],
                                "pageInfo": {
                                    "hasPreviousPage": True,
                                    "startCursor": "older",
                                },
                            }
                        }
                    }
                }
            return {
                "repository": {
                    "pullRequest": {
                        "comments": {
                            "nodes": [],
                            "pageInfo": {
                                "hasPreviousPage": False,
                                "startCursor": None,
                            },
                        }
                    }
                }
            }

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    gh = UnlimitedCommentsGitHub()
    processor = ActivityRepoProcessor("acme", "api", gh, Monitor(), {"depth": 0})

    assert await processor._has_abandonment_notice(9) is False
    assert gh.before_values == [None, "older"]


@pytest.mark.anyio
async def test_collects_bounded_workflow_health(monkeypatch):
    class WorkflowGitHub(ActivityGitHub):
        def getiter(self, url: str, *, url_vars=None, iterable_key=None):
            if url.endswith("/actions/runs?status=completed"):

                async def workflow_runs():
                    yield {
                        "name": "test",
                        "conclusion": "failure",
                        "head_branch": "main",
                        "updated_at": "2026-11-28T00:00:00Z",
                        "html_url": "https://example.test/runs/1",
                        "run_attempt": 2,
                    }
                    yield {
                        "name": "test",
                        "conclusion": "success",
                        "updated_at": "2026-11-27T00:00:00Z",
                        "html_url": "https://example.test/runs/2",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "lint",
                        "conclusion": "success",
                        "updated_at": "2026-10-01T00:00:00Z",
                        "html_url": "https://example.test/runs/3",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "conditional",
                        "conclusion": "skipped",
                        "updated_at": "2026-11-26T00:00:00Z",
                        "html_url": "https://example.test/runs/4",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "test",
                        "conclusion": "failure",
                        "head_branch": "feature/fix",
                        "updated_at": "2026-11-26T00:00:00Z",
                        "html_url": "https://example.test/runs/6",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "unknown branch",
                        "conclusion": "failure",
                        "updated_at": "2026-11-25T00:00:00Z",
                        "html_url": "https://example.test/runs/8",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "old failure",
                        "conclusion": "failure",
                        "updated_at": "2026-10-25T00:00:00Z",
                        "html_url": "https://example.test/runs/7",
                        "run_attempt": 1,
                    }
                    yield {
                        "name": "superseded",
                        "conclusion": "cancelled",
                        "updated_at": "2026-11-25T00:00:00Z",
                        "html_url": "https://example.test/runs/5",
                        "run_attempt": 1,
                    }

                return workflow_runs()
            return super().getiter(url, url_vars=url_vars, iterable_key=iterable_key)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", WorkflowGitHub(), Monitor(), {"since": "2026-11-01T00:00:00Z"}
    ).run()

    assert result.results["workflow"] == {
        "latest_conclusion": "failure",
        "latest_attempt": 2,
        "success_rate": 2 / 6,
        "success_count": 2,
        "failure_count": 4,
        "activity_success_count": 1,
        "last_success_at": "2026-11-27T00:00:00Z",
        "last_failure_at": "2026-11-28T00:00:00Z",
        "failure_workflows": [
            {
                "name": "test",
                "count": 2,
                "last_failure_at": "2026-11-28T00:00:00Z",
            },
            {
                "name": "unknown branch",
                "count": 1,
                "last_failure_at": "2026-11-25T00:00:00Z",
            },
        ],
        "failure_branches": {
            "default_branch": {
                "count": 1,
                "last_failure_at": "2026-11-28T00:00:00Z",
                "workflows": [
                    {
                        "name": "test",
                        "count": 1,
                        "last_failure_at": "2026-11-28T00:00:00Z",
                    }
                ],
            },
            "non_default_branches": {
                "count": 1,
                "last_failure_at": "2026-11-26T00:00:00Z",
                "workflows": [
                    {
                        "name": "test",
                        "count": 1,
                        "last_failure_at": "2026-11-26T00:00:00Z",
                    }
                ],
            },
            "unknown_branch": {
                "count": 1,
                "last_failure_at": "2026-11-25T00:00:00Z",
                "workflows": [
                    {
                        "name": "unknown branch",
                        "count": 1,
                        "last_failure_at": "2026-11-25T00:00:00Z",
                    }
                ],
            },
        },
    }


@pytest.mark.anyio
async def test_workflow_collection_stops_after_twenty_completed_runs(monkeypatch):
    class ManyWorkflowRunsGitHub(ActivityGitHub):
        def __init__(self) -> None:
            self.yielded = 0

        def getiter(self, url: str, *, url_vars=None, iterable_key=None):
            if url.endswith("/actions/runs?status=completed"):

                async def workflow_runs():
                    for number in range(21):
                        self.yielded += 1
                        yield {
                            "name": "test",
                            "conclusion": "success",
                            "updated_at": f"2026-11-{28 - number:02d}T00:00:00Z",
                            "html_url": f"https://example.test/runs/{number}",
                            "run_attempt": 1,
                        }

                return workflow_runs()
            return super().getiter(url, url_vars=url_vars, iterable_key=iterable_key)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    gh = ManyWorkflowRunsGitHub()
    result = await ActivityRepoProcessor("acme", "api", gh, Monitor()).run()

    assert gh.yielded == 20
    assert result.results["workflow"]["success_rate"] == 1.0


@pytest.mark.anyio
async def test_partial_core_graphql_response_retains_unaffected_activity(monkeypatch):
    class PartialCoreGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityCore" in query:
                data = await super().graphql(query, **variables)
                raise GitHubGraphQLPartialDataError(
                    "release unavailable",
                    data=data,
                    errors=(({"path": ["repository", "latestRelease"]}),),
                )
            return await super().graphql(query, **variables)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", PartialCoreGitHub(), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["default_branch_commit_count"] == 12
    assert result.results["latest_release"] is None
    assert result.unavailable["latest_release"].reason == "error"


@pytest.mark.anyio
async def test_partial_default_branch_commit_data_retains_branch_for_workflow_classification(
    monkeypatch,
):
    class PartialDefaultBranchGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityCore" in query:
                data = await super().graphql(query, **variables)
                data["repository"]["defaultBranchRef"]["target"] = None
                return data
            return await super().graphql(query, **variables)

        def getiter(self, url: str, *, url_vars=None, iterable_key=None):
            if url.endswith("/actions/runs?status=completed"):

                async def workflow_runs():
                    yield {
                        "name": "test",
                        "conclusion": "failure",
                        "head_branch": "main",
                        "updated_at": "2026-11-28T00:00:00+10:00",
                        "html_url": "https://example.test/runs/1",
                        "run_attempt": 1,
                    }

                return workflow_runs()
            return super().getiter(url, url_vars=url_vars, iterable_key=iterable_key)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", PartialDefaultBranchGitHub(), Monitor()
    ).run()

    assert result.results["default_branch_last_commit_at"] is None
    assert result.results["workflow"]["failure_branches"] == {
        "default_branch": {
            "count": 1,
            "last_failure_at": "2026-11-27T14:00:00Z",
            "workflows": [
                {
                    "name": "test",
                    "count": 1,
                    "last_failure_at": "2026-11-27T14:00:00Z",
                }
            ],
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
    }


@pytest.mark.anyio
async def test_missing_default_branch_preserves_release_and_issue_activity(monkeypatch):
    class NoDefaultBranchGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityCore" in query:
                data = await super().graphql(query, **variables)
                data["repository"]["defaultBranchRef"] = None
                return data
            return await super().graphql(query, **variables)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", NoDefaultBranchGitHub(), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["default_branch_last_commit_at"] is None
    assert result.unavailable["default_branch_last_commit_at"].reason == "error"
    assert result.results["latest_release"] == {
        "tag": "v1.0.0",
        "published_at": "2026-11-01T00:00:00Z",
    }
    assert result.results["issues"]["opened"] == 7


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("state", "timestamp_field"),
    [
        ("OPEN", "updatedAt"),
        ("CLOSED", "createdAt"),
        ("CLOSED", "updatedAt"),
        ("MERGED", "mergedAt"),
    ],
)
async def test_malformed_pull_request_timestamp_is_scoped_to_pr_metrics(
    monkeypatch, state, timestamp_field
):
    class BadTimestampGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityPullRequests" in query:
                node = {
                    "number": 1,
                    "state": state,
                    "author": {"login": "octocat"},
                    "createdAt": "2026-11-01T00:00:00Z",
                    "updatedAt": "2026-11-02T00:00:00Z",
                    "mergedAt": ("2026-11-03T00:00:00Z" if state == "MERGED" else None),
                    "closedAt": (
                        "2026-11-03T00:00:00Z"
                        if state in {"MERGED", "CLOSED"}
                        else None
                    ),
                    "url": "https://example.test/pull/1",
                }
                node[timestamp_field] = "not-a-timestamp"
                return {
                    "repository": {
                        "pullRequests": {
                            "nodes": [node],
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                        }
                    }
                }
            return await super().graphql(query, **variables)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", BadTimestampGitHub(), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["pull_requests"] is None
    assert result.unavailable["pull_requests"].reason == "error"
    assert result.results["latest_release"]["tag"] == "v1.0.0"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("state", "timestamp_field"),
    [("MERGED", "mergedAt"), ("CLOSED", "closedAt")],
)
async def test_missing_state_required_dependabot_lifecycle_timestamp_is_unavailable(
    monkeypatch, state, timestamp_field
):
    class MissingLifecycleTimestampGitHub(ActivityGitHub):
        async def graphql(self, query: str, **variables):
            if "ActivityPullRequests" in query:
                node = {
                    "number": 1,
                    "state": state,
                    "author": {"login": "dependabot"},
                    "createdAt": "2026-11-01T00:00:00Z",
                    "updatedAt": "2026-11-02T00:00:00Z",
                    "mergedAt": "2026-11-03T00:00:00Z",
                    "closedAt": "2026-11-03T00:00:00Z",
                    "url": "https://example.test/pull/1",
                }
                node[timestamp_field] = None
                return {
                    "repository": {
                        "pullRequests": {
                            "nodes": [node],
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                        }
                    }
                }
            return await super().graphql(query, **variables)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", MissingLifecycleTimestampGitHub(), Monitor()
    ).run()

    assert result.results["dependabot_pull_requests"] is None
    assert result.unavailable["dependabot_pull_requests"].reason == "error"


@pytest.mark.anyio
@pytest.mark.parametrize("conclusion", ["success", "skipped", "cancelled"])
async def test_malformed_workflow_timestamp_is_scoped_to_workflow(
    monkeypatch, conclusion
):
    class BadWorkflowTimestampGitHub(ActivityGitHub):
        def getiter(self, url: str, *, url_vars=None, iterable_key=None):
            if url.endswith("/actions/runs?status=completed"):

                async def workflow_runs():
                    yield {
                        "name": "test",
                        "conclusion": conclusion,
                        "updated_at": "not-a-timestamp",
                        "html_url": "https://example.test/runs/1",
                        "run_attempt": 1,
                    }

                return workflow_runs()
            return super().getiter(url, url_vars=url_vars, iterable_key=iterable_key)

    monkeypatch.setattr("ghbot.modes.activity.github_api_call", _passthrough)
    result = await ActivityRepoProcessor(
        "acme", "api", BadWorkflowTimestampGitHub(), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["workflow"] is None
    assert result.unavailable["workflow"].reason == "error"
    assert result.results["latest_release"]["tag"] == "v1.0.0"
