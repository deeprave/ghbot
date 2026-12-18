"""Repository activity scanning and reporting mode."""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import click

from ghbot.errors import (
    FatalError,
    GitHubApiError,
    GitHubGraphQLPartialDataError,
    GitHubPrimaryRateLimitError,
    GitHubSecondaryRateLimitError,
)
from ghbot.github.client import github_api_call
from ghbot.log import get_logger
from ghbot.processor import (
    FeedbackEvent,
    GitHubClient,
    Monitor,
    RepoResult,
    UnavailableReason,
    display_metric,
    is_dependabot_login,
    record_unavailable,
    report_metadata,
    unavailable_reason,
)
from ghbot.report_style import (
    TableColumn,
    TableReportStyle,
    output_format,
    write_report,
)
from ghbot.runner import run_mode
from ghbot.since import parse_since

log = get_logger(__name__)

_ACTIVITY_CORE_QUERY = """
query ActivityCore($owner: String!, $repo: String!) {
  repository(owner: $owner, name: $repo) {
    defaultBranchRef {
      name
      target {
        ... on Commit { committedDate history(first: 1) { totalCount } }
      }
    }
    latestRelease { tagName publishedAt }
    hasIssuesEnabled
    openIssues: issues(first: 1, states: OPEN, orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount nodes { createdAt }
    }
    closedIssues: issues(first: 1, states: CLOSED) { totalCount }
  }
}
"""

_ACTIVITY_BRANCHES_QUERY = """
query ActivityBranches($owner: String!, $repo: String!, $after: String) {
  repository(owner: $owner, name: $repo) {
    refs(first: 100, refPrefix: "refs/heads/", after: $after) {
      nodes { target { ... on Commit { committedDate } } }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""

_ACTIVITY_PULL_REQUESTS_QUERY = """
query ActivityPullRequests($owner: String!, $repo: String!, $after: String) {
  repository(owner: $owner, name: $repo) {
    pullRequests(first: 100, after: $after, states: [OPEN, CLOSED, MERGED]) {
      nodes { number state author { login } createdAt updatedAt mergedAt closedAt url }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""

_ACTIVITY_DEPENDABOT_COMMENTS_QUERY = """
query ActivityDependabotComments(
  $owner: String!, $repo: String!, $number: Int!, $last: Int!, $before: String
) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      comments(last: $last, before: $before) {
        nodes { author { login } body }
        pageInfo { hasPreviousPage startCursor }
      }
    }
  }
}
"""


def _parse_since(value: str) -> datetime:
    """Parse an offset-aware ISO-8601 instant as UTC."""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("--since must be an ISO-8601 timestamp") from error
    if parsed.tzinfo is None:
        raise ValueError("--since must be an ISO-8601 timestamp with an offset")
    return parsed.astimezone(UTC)


def _utc_timestamp(value: str) -> str:
    """Normalise an offset-aware ISO-8601 instant to canonical UTC/Z text."""
    return _parse_since(value).isoformat().replace("+00:00", "Z")


def _activity_window_start(value: str | None, now: datetime) -> datetime:
    """Return the requested activity-window start, defaulting to thirty days."""
    return _parse_since(value) if value is not None else now - timedelta(days=30)


def _is_bot_account(account: object) -> bool:
    """Return whether a GitHub account record identifies a bot."""
    if not isinstance(account, dict):
        return False
    login = account.get("login")
    return account.get("type") == "Bot" or (
        isinstance(login, str) and login.endswith("[bot]")
    )


def _metric_total(values: list[int | None]) -> int | None:
    """Return a complete aggregate, or unavailable when any input is unavailable."""
    return (
        None
        if any(value is None for value in values)
        else sum(value for value in values if value is not None)
    )


@dataclass(frozen=True, slots=True)
class ActivityOptions:
    """Validated per-run controls for activity collection."""

    since: datetime | None
    stale_days: int
    depth: int | None

    @classmethod
    def from_mapping(cls, options: dict[str, Any]) -> ActivityOptions:
        raw_since = options.get("since")
        since = _parse_since(raw_since) if isinstance(raw_since, str) else None
        raw_stale_days = options.get("stale_days", 30)
        raw_depth = options.get("depth", 100)
        if not isinstance(raw_stale_days, int) or raw_stale_days < 1:
            raise ValueError("stale_days must be a positive integer")
        if not isinstance(raw_depth, int) or raw_depth < 0:
            raise ValueError("depth must be a non-negative integer")
        return cls(since=since, stale_days=raw_stale_days, depth=raw_depth or None)


def _validate_since(
    _ctx: click.Context, _param: click.Parameter, value: str | None
) -> str | None:
    """Resolve a user-supplied cutoff once before scanning."""
    if value is None:
        return None
    try:
        return parse_since(value).isoformat().replace("+00:00", "Z")
    except ValueError as error:
        raise click.BadParameter(str(error)) from error


class ActivityRepoProcessor:
    """Collect repository activity metrics for one repository."""

    def __init__(
        self,
        owner: str,
        repo: str,
        gh: GitHubClient,
        monitor: Monitor,
        options: dict[str, Any] | None = None,
        *,
        owner_type: str | None = None,
    ) -> None:
        if not owner:
            raise ValueError("owner must be a non-empty string")
        if not repo:
            raise ValueError("repo must be a non-empty string")
        self._owner = owner
        self._repo = repo
        self._gh = gh
        self._monitor = monitor
        self._options = ActivityOptions.from_mapping(options or {})
        self._owner_type = owner_type
        self._dependabot_candidates: list[dict[str, object]] = []
        self._pull_requests_collected = False

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def repo(self) -> str:
        return self._repo

    async def run(self) -> RepoResult:
        """Collect the independent activity metric groups."""
        result = RepoResult(owner=self._owner, repo=self._repo)
        await self._monitor.send_event(
            FeedbackEvent("progress", "info", "activity processing started")
        )
        try:
            await self._fetch_core_activity(result)
            await self._fetch_branch_activity(result)
            await self._fetch_contributors(result)
            await self._fetch_pull_requests(result)
            await self._fetch_dependabot_abandonment(result)
            await self._fetch_workflow_health(result)
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError, FatalError):
            raise
        except Exception as error:  # noqa: BLE001 - processors return failed results.
            result.status = "failed"
            result.errors.append(str(error))
            await self._monitor.send_event(
                FeedbackEvent("error", "error", f"unexpected activity error: {error}")
            )
        else:
            if result.errors:
                result.status = (
                    "partial"
                    if any(value is not None for value in result.results.values())
                    else "failed"
                )
        await self._monitor.send_event(
            FeedbackEvent("progress", "debug", "activity processing finished")
        )
        return result

    async def _fetch_core_activity(self, result: RepoResult) -> None:
        try:
            async with github_api_call(self._gh):
                data = await self._gh.graphql(
                    _ACTIVITY_CORE_QUERY, owner=self._owner, repo=self._repo
                )
            if not isinstance(data, Mapping):
                raise GitHubApiError("activity response is invalid")
            repository = data.get("repository")
            if not isinstance(repository, Mapping):
                raise GitHubApiError("activity response has no repository data")
            await self._project_core_activity(result, repository)
        except GitHubGraphQLPartialDataError as error:
            repository = error.data.get("repository")
            if not isinstance(repository, Mapping):
                await self._record_fetch_error(
                    result,
                    (
                        "default_branch_last_commit_at",
                        "default_branch_commit_count",
                        "latest_release",
                        "issues",
                    ),
                    "core activity",
                    error,
                )
            else:
                try:
                    await self._project_core_activity(result, repository)
                finally:
                    await self._record_partial_core_error(result, error)
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except GitHubApiError as error:
            await self._record_fetch_error(
                result,
                (
                    "default_branch_last_commit_at",
                    "default_branch_commit_count",
                    "latest_release",
                    "issues",
                ),
                "core activity",
                error,
            )

    async def _record_partial_core_error(
        self, result: RepoResult, error: GitHubGraphQLPartialDataError
    ) -> None:
        affected: set[str] = set()
        for details in error.errors:
            path = details.get("path")
            if not isinstance(path, list):
                affected.update(
                    {
                        "default_branch_last_commit_at",
                        "default_branch_commit_count",
                        "latest_release",
                        "issues",
                    }
                )
                continue
            if "defaultBranchRef" in path:
                affected.update(
                    {"default_branch_last_commit_at", "default_branch_commit_count"}
                )
            if "latestRelease" in path:
                affected.add("latest_release")
            if any(
                field in path
                for field in ("hasIssuesEnabled", "openIssues", "closedIssues")
            ):
                affected.add("issues")
        if not affected:
            affected.update(
                {
                    "default_branch_last_commit_at",
                    "default_branch_commit_count",
                    "latest_release",
                    "issues",
                }
            )
        await self._record_fetch_error(
            result,
            tuple(sorted(affected)),
            "partial core activity",
            error,
            reason=_graphql_error_reason(error),
        )

    async def _project_core_activity(
        self, result: RepoResult, repository: Mapping[str, object]
    ) -> None:
        for metrics, subject, projector in (
            (
                ("default_branch_last_commit_at", "default_branch_commit_count"),
                "default branch activity",
                self._project_default_branch_activity,
            ),
            (("latest_release",), "latest release", self._project_latest_release),
            (("issues",), "issues", self._project_issues),
        ):
            try:
                projector(result, repository)
            except GitHubApiError as error:
                await self._record_fetch_error(result, metrics, subject, error)

    @staticmethod
    def _project_default_branch_activity(
        result: RepoResult, repository: Mapping[str, object]
    ) -> None:
        branch = repository.get("defaultBranchRef")
        if not isinstance(branch, Mapping):
            raise GitHubApiError("activity response has no default branch")
        name = branch.get("name")
        if isinstance(name, str) and name:
            result.results["default_branch"] = name
        target = branch.get("target")
        if not isinstance(target, Mapping):
            raise GitHubApiError("activity response has no default branch commit")
        history = target.get("history")
        if not isinstance(history, Mapping) or not isinstance(
            history.get("totalCount"), int
        ):
            raise GitHubApiError("activity response has an invalid commit count")
        committed_at = target.get("committedDate")
        if not isinstance(committed_at, str):
            raise GitHubApiError("activity response has an invalid commit timestamp")
        result.results["default_branch_last_commit_at"] = committed_at
        result.results["default_branch_commit_count"] = history["totalCount"]

    @staticmethod
    def _project_latest_release(
        result: RepoResult, repository: Mapping[str, object]
    ) -> None:
        release = repository.get("latestRelease")
        if release is None:
            result.results["latest_release"] = None
        elif isinstance(release, Mapping):
            result.results["latest_release"] = {
                "tag": release.get("tagName"),
                "published_at": release.get("publishedAt"),
            }
        else:
            raise GitHubApiError("activity response has an invalid release")

    @staticmethod
    def _project_issues(result: RepoResult, repository: Mapping[str, object]) -> None:
        enabled = repository.get("hasIssuesEnabled")
        if enabled is False:
            result.results["issues"] = {
                "enabled": False,
                "opened": None,
                "closed": None,
                "open_count": None,
                "oldest_open_created_at": None,
            }
            return
        if enabled is not True:
            raise GitHubApiError("activity response has an invalid issues state")
        open_issues = repository.get("openIssues")
        closed_issues = repository.get("closedIssues")
        if not isinstance(open_issues, Mapping) or not isinstance(
            closed_issues, Mapping
        ):
            raise GitHubApiError("activity response has invalid issue metrics")
        open_count = open_issues.get("totalCount")
        closed_count = closed_issues.get("totalCount")
        if not isinstance(open_count, int) or not isinstance(closed_count, int):
            raise GitHubApiError("activity response has invalid issue totals")
        nodes = open_issues.get("nodes")
        if not isinstance(nodes, list):
            raise GitHubApiError("activity response has invalid open issue records")
        oldest = (
            nodes[0].get("createdAt")
            if nodes and isinstance(nodes[0], Mapping)
            else None
        )
        result.results["issues"] = {
            "enabled": True,
            "opened": open_count + closed_count,
            "closed": closed_count,
            "open_count": open_count,
            "oldest_open_created_at": oldest,
        }

    async def _fetch_branch_activity(self, result: RepoResult) -> None:
        after = None
        seen_cursors: set[str] = set()
        latest: str | None = None
        try:
            while True:
                async with github_api_call(self._gh):
                    data = await self._gh.graphql(
                        _ACTIVITY_BRANCHES_QUERY,
                        owner=self._owner,
                        repo=self._repo,
                        after=after,
                    )
                connection = _connection(data, "refs")
                nodes = cast(list[object], connection["nodes"])
                page_info = cast(Mapping[str, object], connection["pageInfo"])
                for node in nodes:
                    if not isinstance(node, Mapping):
                        raise GitHubApiError("activity branch response is invalid")
                    target = node.get("target")
                    timestamp = (
                        target.get("committedDate")
                        if isinstance(target, Mapping)
                        else None
                    )
                    if isinstance(timestamp, str) and (
                        latest is None or timestamp > latest
                    ):
                        latest = timestamp
                if not page_info["hasNextPage"]:
                    break
                after = page_info["endCursor"]
                if not isinstance(after, str) or not after or after in seen_cursors:
                    raise GitHubApiError(
                        "activity branch response has an invalid cursor"
                    )
                seen_cursors.add(after)
            result.results["any_branch_last_commit_at"] = latest
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except GitHubApiError as error:
            await self._record_fetch_error(
                result, ("any_branch_last_commit_at",), "branch activity", error
            )

    async def _fetch_contributors(self, result: RepoResult) -> None:
        try:
            async with github_api_call(self._gh):
                contributors = [
                    entry
                    async for entry in self._gh.getiter(
                        "/repos/{owner}/{repo}/contributors",
                        url_vars={"owner": self._owner, "repo": self._repo},
                    )
                ]
            logins = {
                entry["login"]
                for entry in contributors
                if isinstance(entry, dict)
                and isinstance(entry.get("login"), str)
                and not _is_bot_account(entry)
            }
            result.results["unique_contributors"] = len(logins)
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except GitHubApiError as error:
            await self._record_fetch_error(
                result, ("unique_contributors",), "contributors", error
            )

    async def _fetch_pull_requests(self, result: RepoResult) -> None:
        after = None
        seen_cursors: set[str] = set()
        counts = {"opened": 0, "merged": 0, "closed_without_merge": 0}
        dependabot_counts = {"open": 0, "merged": 0, "ignored": 0}
        dependabot_records: dict[str, list[dict[str, object]]] = {
            "open": [],
            "merged": [],
            "ignored": [],
        }
        open_records: list[dict[str, object]] = []
        latest_merged: dict[str, object] | None = None
        dependabot_candidates: list[dict[str, object]] = []
        try:
            while True:
                async with github_api_call(self._gh):
                    data = await self._gh.graphql(
                        _ACTIVITY_PULL_REQUESTS_QUERY,
                        owner=self._owner,
                        repo=self._repo,
                        after=after,
                    )
                connection = _connection(data, "pullRequests")
                nodes = cast(list[object], connection["nodes"])
                page_info = cast(Mapping[str, object], connection["pageInfo"])
                for node in nodes:
                    record = _pull_request_record(node)
                    counts["opened"] += 1
                    category = _pull_request_category(record)
                    if category is not None:
                        dependabot_counts[category] += 1
                        dependabot_records[category].append(record)
                        dependabot_candidates.append(record)
                    state = record["state"]
                    if state == "OPEN":
                        open_records.append(record)
                    elif state == "MERGED":
                        counts["merged"] += 1
                        if latest_merged is None or str(record["merged_at"]) > str(
                            latest_merged["merged_at"]
                        ):
                            latest_merged = record
                    elif state == "CLOSED":
                        counts["closed_without_merge"] += 1
                if not page_info["hasNextPage"]:
                    break
                after = page_info["endCursor"]
                if not isinstance(after, str) or not after or after in seen_cursors:
                    raise GitHubApiError(
                        "activity pull-request response has an invalid cursor"
                    )
                seen_cursors.add(after)
            self._dependabot_candidates = sorted(
                dependabot_candidates,
                key=lambda record: str(record["updated_at"]),
                reverse=True,
            )
            oldest_open = (
                min(open_records, key=lambda record: str(record["created_at"]))
                if open_records
                else None
            )
            stale_before = datetime.now(UTC) - timedelta(days=self._options.stale_days)
            stale_records = [
                record
                for record in open_records
                if _parse_since(str(record["updated_at"])) < stale_before
            ]
            result.results["pull_requests"] = counts
            result.results["open_pull_requests"] = {
                "count": len(open_records),
                "oldest_created_at": (
                    oldest_open["created_at"] if oldest_open is not None else None
                ),
            }
            result.results["stale_pull_requests"] = {
                "count": len(stale_records),
                "oldest_updated_at": (
                    min(stale_records, key=lambda record: str(record["updated_at"]))[
                        "updated_at"
                    ]
                    if stale_records
                    else None
                ),
            }
            result.results["latest_merged_pull_request"] = (
                {
                    "number": latest_merged["number"],
                    "url": latest_merged["url"],
                    "merged_at": latest_merged["merged_at"],
                }
                if latest_merged is not None
                else None
            )
            oldest_dependabot_open = _oldest_record(
                dependabot_records["open"], "created_at"
            )
            latest_dependabot_merged = _latest_record(
                dependabot_records["merged"], "merged_at"
            )
            latest_dependabot_ignored = _latest_record(
                dependabot_records["ignored"], "closed_at"
            )
            result.results["dependabot_pull_requests"] = {
                **dependabot_counts,
                "oldest_open_created_at": _record_value(
                    oldest_dependabot_open, "created_at"
                ),
                "latest_merged_at": _record_value(
                    latest_dependabot_merged, "merged_at"
                ),
                "latest_closed_without_merge_at": _record_value(
                    latest_dependabot_ignored, "closed_at"
                ),
            }
            self._pull_requests_collected = True
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except ValueError:
            await self._record_fetch_error(
                result,
                (
                    "pull_requests",
                    "open_pull_requests",
                    "stale_pull_requests",
                    "latest_merged_pull_request",
                    "dependabot_pull_requests",
                ),
                "pull-request timestamps",
                GitHubApiError("activity pull-request timestamps are invalid"),
            )
        except GitHubApiError as error:
            await self._record_fetch_error(
                result,
                (
                    "pull_requests",
                    "open_pull_requests",
                    "stale_pull_requests",
                    "latest_merged_pull_request",
                    "dependabot_pull_requests",
                ),
                "pull requests",
                error,
            )

    async def _fetch_dependabot_abandonment(self, result: RepoResult) -> None:
        if not self._pull_requests_collected:
            await self._record_fetch_error(
                result,
                ("dependabot_abandonment_notice",),
                "Dependabot abandonment notice",
                GitHubApiError("pull-request data is unavailable"),
            )
            return
        candidates = self._dependabot_candidates
        if self._options.depth is not None:
            candidates = candidates[: self._options.depth]
        try:
            for candidate in candidates:
                if await self._has_abandonment_notice(cast(int, candidate["number"])):
                    result.results["dependabot_abandonment_notice"] = {
                        key: candidate[key] for key in ("number", "url", "updated_at")
                    }
                    return
            result.results["dependabot_abandonment_notice"] = None
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except GitHubApiError as error:
            await self._record_fetch_error(
                result,
                ("dependabot_abandonment_notice",),
                "Dependabot abandonment notice",
                error,
            )

    async def _has_abandonment_notice(self, number: int) -> bool:
        """Inspect a bounded (or explicitly unlimited) comment history transiently."""
        before = None
        seen_cursors: set[str] = set()
        remaining = self._options.depth
        while remaining is None or remaining > 0:
            last = 100 if remaining is None else min(remaining, 100)
            async with github_api_call(self._gh):
                data = await self._gh.graphql(
                    _ACTIVITY_DEPENDABOT_COMMENTS_QUERY,
                    owner=self._owner,
                    repo=self._repo,
                    number=number,
                    last=last,
                    before=before,
                )
            connection = _pull_request_comments_connection(data)
            nodes = cast(list[object], connection["nodes"])
            page_info = cast(Mapping[str, object], connection["pageInfo"])
            for node in nodes:
                if not isinstance(node, Mapping):
                    raise GitHubApiError("Dependabot comment response is malformed")
                author = node.get("author")
                login = author.get("login") if isinstance(author, Mapping) else None
                body = node.get("body")
                if (
                    is_dependabot_login(login)
                    and isinstance(body, str)
                    and _is_abandonment_notice(body)
                ):
                    return True
            if remaining is not None:
                remaining -= len(nodes)
                if remaining <= 0:
                    return False
            if not page_info["hasPreviousPage"]:
                return False
            before = page_info["startCursor"]
            if not isinstance(before, str) or not before or before in seen_cursors:
                raise GitHubApiError(
                    "Dependabot comment response has an invalid cursor"
                )
            seen_cursors.add(before)
        return False

    async def _fetch_workflow_health(self, result: RepoResult) -> None:
        try:
            runs: list[Mapping[str, object]] = []
            async with github_api_call(self._gh):
                async for entry in self._gh.getiter(
                    "/repos/{owner}/{repo}/actions/runs?status=completed",
                    url_vars={"owner": self._owner, "repo": self._repo},
                    iterable_key="workflow_runs",
                ):
                    if not isinstance(entry, Mapping):
                        raise GitHubApiError("workflow response is malformed")
                    runs.append(entry)
                    if len(runs) == 20:
                        break
            result.results["workflow"] = _workflow_metrics(
                runs,
                _activity_window_start(
                    self._options.since.isoformat(), datetime.now(UTC)
                )
                if self._options.since is not None
                else _activity_window_start(None, datetime.now(UTC)),
                result.results.get("default_branch"),
            )
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except ValueError:
            await self._record_fetch_error(
                result,
                ("workflow",),
                "workflow timestamps",
                GitHubApiError("workflow timestamps are invalid"),
            )
        except GitHubApiError as error:
            await self._record_fetch_error(
                result, ("workflow",), "workflow runs", error
            )

    async def _record_fetch_error(
        self,
        result: RepoResult,
        metrics: tuple[str, ...],
        subject: str,
        error: GitHubApiError,
        *,
        reason: UnavailableReason | None = None,
    ) -> None:
        for metric in metrics:
            result.results[metric] = None
        record_unavailable(
            result,
            *metrics,
            reason=reason or unavailable_reason(error),
            error=error,
        )
        result.errors.append(f"{subject}: {error}")
        await self._monitor.send_event(
            FeedbackEvent("fetch", "error", f"failed to fetch {subject}: {error}")
        )


def _connection(data: object, name: str) -> Mapping[str, object]:
    """Return a validated repository GraphQL connection."""
    if not isinstance(data, Mapping):
        raise GitHubApiError("activity response is invalid")
    repository = data.get("repository")
    if not isinstance(repository, Mapping):
        raise GitHubApiError("activity response has no repository data")
    connection = repository.get(name)
    if not isinstance(connection, Mapping):
        raise GitHubApiError(f"activity response has no {name} connection")
    nodes = connection.get("nodes")
    page_info = connection.get("pageInfo")
    if not isinstance(nodes, list) or not isinstance(page_info, Mapping):
        raise GitHubApiError(f"activity response has an invalid {name} connection")
    if not isinstance(page_info.get("hasNextPage"), bool):
        raise GitHubApiError(f"activity response has invalid {name} pagination")
    return {"nodes": nodes, "pageInfo": page_info}


def _pull_request_record(node: object) -> dict[str, object]:
    """Project one validated pull-request node without retaining its raw payload."""
    if not isinstance(node, Mapping):
        raise GitHubApiError("activity pull-request response is invalid")
    number = node.get("number")
    state = node.get("state")
    created_at = node.get("createdAt")
    updated_at = node.get("updatedAt")
    merged_at = node.get("mergedAt")
    closed_at = node.get("closedAt")
    url = node.get("url")
    author = node.get("author")
    login = author.get("login") if isinstance(author, Mapping) else None
    if (
        not isinstance(number, int)
        or state not in {"OPEN", "MERGED", "CLOSED"}
        or not isinstance(created_at, str)
        or not isinstance(updated_at, str)
        or not isinstance(url, str)
        or (merged_at is not None and not isinstance(merged_at, str))
        or (closed_at is not None and not isinstance(closed_at, str))
        or (is_dependabot_login(login) and state == "MERGED" and merged_at is None)
        or (is_dependabot_login(login) and state == "CLOSED" and closed_at is None)
    ):
        raise GitHubApiError("activity pull-request response is malformed")
    created_at = _utc_timestamp(created_at)
    updated_at = _utc_timestamp(updated_at)
    if merged_at is not None:
        merged_at = _utc_timestamp(merged_at)
    if closed_at is not None:
        closed_at = _utc_timestamp(closed_at)
    return {
        "number": number,
        "state": state,
        "author_login": login,
        "created_at": created_at,
        "updated_at": updated_at,
        "merged_at": merged_at,
        "closed_at": closed_at,
        "url": url,
    }


def _pull_request_category(record: Mapping[str, object]) -> str | None:
    """Classify a Dependabot pull request by lifecycle state."""
    if not is_dependabot_login(record.get("author_login")):
        return None
    state = record["state"]
    if state == "OPEN":
        return "open"
    if state == "MERGED":
        return "merged"
    return "ignored"


def _oldest_record(
    records: list[dict[str, object]], timestamp_key: str
) -> dict[str, object] | None:
    """Return the record with the earliest available timestamp."""
    candidates = [record for record in records if record.get(timestamp_key) is not None]
    return (
        min(candidates, key=lambda record: str(record[timestamp_key]))
        if candidates
        else None
    )


def _latest_record(
    records: list[dict[str, object]], timestamp_key: str
) -> dict[str, object] | None:
    """Return the record with the latest available timestamp."""
    candidates = [record for record in records if record.get(timestamp_key) is not None]
    return (
        max(candidates, key=lambda record: str(record[timestamp_key]))
        if candidates
        else None
    )


def _record_value(record: Mapping[str, object] | None, key: str) -> object:
    """Return a projected timestamp or null when no matching record exists."""
    return record.get(key) if record is not None else None


def _pull_request_comments_connection(data: object) -> Mapping[str, object]:
    """Return a validated comments connection from a pull-request response."""
    if not isinstance(data, Mapping):
        raise GitHubApiError("Dependabot comment response is invalid")
    repository = data.get("repository")
    if not isinstance(repository, Mapping):
        raise GitHubApiError("Dependabot comment response has no repository data")
    pull_request = repository.get("pullRequest")
    if not isinstance(pull_request, Mapping):
        raise GitHubApiError("Dependabot comment response has no pull request")
    connection = pull_request.get("comments")
    if not isinstance(connection, Mapping):
        raise GitHubApiError("Dependabot comment response has no comments")
    nodes = connection.get("nodes")
    page_info = connection.get("pageInfo")
    if not isinstance(nodes, list) or not isinstance(page_info, Mapping):
        raise GitHubApiError("Dependabot comment response is malformed")
    if not isinstance(page_info.get("hasPreviousPage"), bool):
        raise GitHubApiError("Dependabot comment response has invalid pagination")
    return {"nodes": nodes, "pageInfo": page_info}


def _is_abandonment_notice(body: str) -> bool:
    """Recognise only Dependabot's repository-monitoring abandonment signal."""
    message = body.casefold()
    stopped_monitoring = (
        "stopped checking this repository" in message
        or "stopped monitoring this repository" in message
    )
    condition = any(
        phrase in message
        for phrase in ("inactive", "not supported", "no longer supported", "archived")
    )
    return stopped_monitoring and condition


def _graphql_error_reason(error: GitHubGraphQLPartialDataError) -> UnavailableReason:
    """Normalise GraphQL permission errors for unavailable metadata."""
    for details in error.errors:
        extensions = details.get("extensions")
        code = extensions.get("code") if isinstance(extensions, Mapping) else None
        if code == "FORBIDDEN" or details.get("type") == "FORBIDDEN":
            return "forbidden"
    return "error"


def _workflow_metrics(
    runs: list[Mapping[str, object]], window_start: datetime, default_branch: object
) -> dict[str, object]:
    """Project the most recent bounded completed workflow-run set."""
    projected: list[dict[str, object]] = []
    for run in runs:
        conclusion = run.get("conclusion")
        completed_at = run.get("updated_at")
        name = run.get("name")
        url = run.get("html_url")
        attempt = run.get("run_attempt")
        head_branch = run.get("head_branch")
        if (
            not isinstance(conclusion, str)
            or not isinstance(completed_at, str)
            or not isinstance(name, str)
            or not isinstance(url, str)
            or not isinstance(attempt, int)
        ):
            raise GitHubApiError("workflow response is malformed")
        completed_at = _utc_timestamp(completed_at)
        projected.append(
            {
                "name": name,
                "conclusion": conclusion,
                "completed_at": completed_at,
                "url": url,
                "attempt": attempt,
                "head_branch": head_branch,
            }
        )
    projected.sort(key=lambda run: str(run["completed_at"]), reverse=True)
    latest = projected[0] if projected else None
    successes = [run for run in projected if run["conclusion"] == "success"]
    failures = [run for run in projected if run["conclusion"] == "failure"]
    eligible_runs = [*successes, *failures]
    period_failures = [
        run
        for run in projected
        if run["conclusion"] == "failure"
        and _parse_since(str(run["completed_at"])) >= window_start
    ]
    period_successes = [
        run
        for run in projected
        if run["conclusion"] == "success"
        and _parse_since(str(run["completed_at"])) >= window_start
    ]
    failure_groups: dict[str, dict[str, object]] = {}
    for run in period_failures:
        name = str(run["name"])
        group = failure_groups.setdefault(
            name,
            {"name": name, "count": 0, "last_failure_at": run["completed_at"]},
        )
        count = group.get("count")
        if not isinstance(count, int):
            raise GitHubApiError("workflow failure group has an invalid count")
        group["count"] = count + 1
    grouped_failures = sorted(
        failure_groups.values(),
        key=lambda group: str(group["last_failure_at"]),
        reverse=True,
    )
    branch_failures = None
    if isinstance(default_branch, str) and default_branch:
        default_branch_runs = [
            run for run in period_failures if run.get("head_branch") == default_branch
        ]
        non_default_branch_runs = [
            run
            for run in period_failures
            if isinstance(run.get("head_branch"), str)
            and bool(run["head_branch"])
            and run["head_branch"] != default_branch
        ]
        unknown_branch_runs = [
            run
            for run in period_failures
            if not isinstance(run.get("head_branch"), str) or not run["head_branch"]
        ]
        branch_failures = {
            "default_branch": _workflow_failure_group(default_branch_runs),
            "non_default_branches": _workflow_failure_group(non_default_branch_runs),
            "unknown_branch": _workflow_failure_group(unknown_branch_runs),
        }
    return {
        "latest_conclusion": latest["conclusion"] if latest is not None else None,
        "latest_attempt": (
            latest["attempt"]
            if latest is not None and latest["conclusion"] == "failure"
            else None
        ),
        "success_rate": len(successes) / len(eligible_runs) if eligible_runs else None,
        "success_count": len(successes),
        "failure_count": len(failures),
        "activity_success_count": len(period_successes),
        "last_success_at": successes[0]["completed_at"] if successes else None,
        "last_failure_at": failures[0]["completed_at"] if failures else None,
        "failure_workflows": grouped_failures,
        "failure_branches": branch_failures,
    }


def _workflow_failure_group(runs: list[dict[str, object]]) -> dict[str, object]:
    groups: dict[str, dict[str, object]] = {}
    for run in runs:
        name = str(run["name"])
        group = groups.setdefault(
            name, {"name": name, "count": 0, "last_failure_at": run["completed_at"]}
        )
        count = group.get("count")
        if not isinstance(count, int):
            raise GitHubApiError("workflow branch failure group has an invalid count")
        group["count"] = count + 1
    workflows = sorted(
        groups.values(), key=lambda group: str(group["last_failure_at"]), reverse=True
    )
    return {
        "count": len(runs),
        "last_failure_at": max(
            (str(run["completed_at"]) for run in runs), default=None
        ),
        "workflows": workflows,
    }


@dataclass(slots=True)
class ActivityCollectionReport:
    """Collection report for activity repository results."""

    results: list[RepoResult] = field(default_factory=list)

    def add(self, result: RepoResult) -> None:
        self.results.append(result)

    def document(self) -> dict[str, object]:
        return {
            "summary": _activity_summary(self.results),
            "repositories": [_activity_document(result) for result in self.results],
        }

    def render(self, format: str = "plain") -> str:
        if format == "json":
            return json.dumps(self.document(), indent=2) + "\n"
        if format == "table":
            return _activity_table(self.results)
        return _activity_plain(self.results)


_ACTIVITY_METRICS = (
    "default_branch_last_commit_at",
    "default_branch_commit_count",
    "any_branch_last_commit_at",
    "latest_release",
    "latest_merged_pull_request",
    "unique_contributors",
    "pull_requests",
    "open_pull_requests",
    "stale_pull_requests",
    "issues",
    "dependabot_pull_requests",
    "dependabot_abandonment_notice",
    "workflow",
)


def _activity_document(result: RepoResult) -> dict[str, object]:
    """Return one repository's report document without internal collector state."""
    return {
        "owner": result.owner,
        "repo": result.repo,
        "repository": f"{result.owner}/{result.repo}",
        **{metric: result.results.get(metric) for metric in _ACTIVITY_METRICS},
        **report_metadata(result),
    }


def _activity_summary(results: list[RepoResult]) -> dict[str, object]:
    """Summarise only complete aggregate metrics across repository reports."""
    return {
        "repos_scanned": len(results),
        "default_branch_commit_count": _metric_total(
            [
                value if isinstance(value, int) else None
                for value in (
                    result.results.get("default_branch_commit_count")
                    for result in results
                )
            ]
        ),
    }


def _activity_plain(results: list[RepoResult]) -> str:
    """Render readable, detailed activity blocks."""
    lines = [f"Repositories scanned: {len(results)}"]
    for result in results:
        lines.extend(
            [
                "",
                f"{result.owner}/{result.repo}",
                f"  Default branch last commit: {display_metric(result, 'default_branch_last_commit_at', result.results.get('default_branch_last_commit_at'))}",
                f"  Any branch last commit: {display_metric(result, 'any_branch_last_commit_at', result.results.get('any_branch_last_commit_at'))}",
                f"  Default branch commits: {display_metric(result, 'default_branch_commit_count', result.results.get('default_branch_commit_count'))}",
                f"  Latest release: {_release_plain(result)}",
                f"  Latest merged pull request: {_merged_pull_request_plain(result)}",
                f"  Contributors: {display_metric(result, 'unique_contributors', result.results.get('unique_contributors'))}",
                f"  Pull requests: {_pull_request_totals_plain(result)}",
                f"  Open pull requests: {_backlog_plain(result, 'open_pull_requests', 'oldest_created_at', 'oldest')}",
                f"  Stale pull requests: {_backlog_plain(result, 'stale_pull_requests', 'oldest_updated_at', 'oldest activity')}",
                f"  Issues: {_issue_totals_plain(result)}",
                f"  Dependabot pull requests: {_dependabot_pull_requests_plain(result)}",
                f"  Dependabot abandonment notice: {_abandonment_plain(result)}",
                f"  Workflow health:{_workflow_plain(result)}",
            ]
        )
    return "\n".join(lines) + "\n"


def _activity_table(results: list[RepoResult]) -> str:
    """Render compact repository comparison rows."""
    columns = [
        TableColumn(name, 0)
        for name in (
            "Repository",
            "Last default commit",
            "Contributors",
            "Open PRs",
            "Stale PRs",
            "Dependabot open",
            "Success rate",
            "Last success",
            "Last failure",
        )
    ]
    style = TableReportStyle()
    separator_columns = [
        TableColumn(column.heading, width)
        for column, width in zip(
            columns, (10, 14, 12, 8, 9, 15, 12, 12, 12), strict=True
        )
    ]
    lines = [style.header(columns), style.separator(separator_columns)]
    for result in results:
        dependabot = result.results.get("dependabot_pull_requests")
        workflow = result.results.get("workflow")
        lines.append(
            style.row(
                columns,
                [
                    f"{result.owner}/{result.repo}",
                    display_metric(
                        result,
                        "default_branch_last_commit_at",
                        result.results.get("default_branch_last_commit_at"),
                    ),
                    display_metric(
                        result,
                        "unique_contributors",
                        result.results.get("unique_contributors"),
                    ),
                    _nested_metric(result, "open_pull_requests", "count"),
                    _nested_metric(result, "stale_pull_requests", "count"),
                    dependabot.get("open")
                    if isinstance(dependabot, Mapping)
                    else display_metric(result, "dependabot_pull_requests", dependabot),
                    _workflow_table_metric(
                        result, workflow, "success_rate", percentage=True
                    ),
                    _workflow_table_metric(result, workflow, "last_success_at"),
                    _workflow_table_metric(result, workflow, "last_failure_at"),
                ],
            )
        )
    return "\n".join(lines) + "\n"


def _nested_metric(result: RepoResult, metric: str, key: str) -> object:
    value = result.results.get(metric)
    if isinstance(value, Mapping):
        return value.get(key)
    return display_metric(result, metric, value)


def _release_plain(result: RepoResult) -> object:
    value = result.results.get("latest_release")
    if isinstance(value, Mapping):
        tag = value.get("tag") or "None"
        published_at = value.get("published_at")
        return f"{tag} ({published_at})" if published_at else tag
    return display_metric(result, "latest_release", value)


def _merged_pull_request_plain(result: RepoResult) -> object:
    value = result.results.get("latest_merged_pull_request")
    if isinstance(value, Mapping):
        return f"#{value.get('number')} ({value.get('merged_at')})"
    return display_metric(result, "latest_merged_pull_request", value)


def _pull_request_totals_plain(result: RepoResult) -> object:
    value = result.results.get("pull_requests")
    if isinstance(value, Mapping):
        return "opened {opened}, merged {merged}, closed without merge {closed}".format(
            opened=value.get("opened"),
            merged=value.get("merged"),
            closed=value.get("closed_without_merge"),
        )
    return display_metric(result, "pull_requests", value)


def _issue_totals_plain(result: RepoResult) -> object:
    value = result.results.get("issues")
    if isinstance(value, Mapping):
        if value.get("enabled") is False:
            return "N/A (disabled)"
        report = "opened {opened}, closed {closed}, open {open_count}".format(
            opened=value.get("opened"),
            closed=value.get("closed"),
            open_count=value.get("open_count"),
        )
        oldest = value.get("oldest_open_created_at")
        return f"{report}; oldest open {oldest}" if oldest else report
    return display_metric(result, "issues", value)


def _backlog_plain(
    result: RepoResult, metric: str, timestamp_key: str, timestamp_label: str
) -> object:
    """Render a backlog count with its relevant oldest timestamp."""
    value = result.results.get(metric)
    if isinstance(value, Mapping):
        count = value.get("count")
        timestamp = value.get(timestamp_key)
        return f"{count}; {timestamp_label} {timestamp}" if timestamp else count
    return display_metric(result, metric, value)


def _abandonment_plain(result: RepoResult) -> object:
    value = result.results.get("dependabot_abandonment_notice")
    if isinstance(value, Mapping):
        return f"#{value.get('number')} ({value.get('updated_at')})"
    return display_metric(result, "dependabot_abandonment_notice", value)


def _dependabot_pull_requests_plain(result: RepoResult) -> object:
    value = result.results.get("dependabot_pull_requests")
    if isinstance(value, Mapping):
        summary = "open {open}, merged {merged}, ignored {ignored}".format(
            open=value.get("open"),
            merged=value.get("merged"),
            ignored=value.get("ignored"),
        )
        dates = (
            ("oldest open", value.get("oldest_open_created_at")),
            ("latest merged", value.get("latest_merged_at")),
            ("latest closed", value.get("latest_closed_without_merge_at")),
        )
        available = [f"{label} {timestamp}" for label, timestamp in dates if timestamp]
        return f"{summary}; " + "; ".join(available) if available else summary
    return display_metric(result, "dependabot_pull_requests", value)


def _workflow_plain(result: RepoResult) -> object:
    value = result.results.get("workflow")
    if not isinstance(value, Mapping):
        return display_metric(result, "workflow", value)

    rate = value.get("success_rate")
    successes = value.get("success_count")
    success_rate = _percentage(rate)
    last_success = value.get("last_success_at") or "none"
    lines = [
        "",
        "    Success:",
        f"      Rate: {success_rate}",
        f"      Count: {successes if isinstance(successes, int) else 'none'}",
        f"      Last: {last_success}",
    ]
    failure_groups = value.get("failure_workflows")
    groups = (
        [group for group in failure_groups if isinstance(group, Mapping)]
        if isinstance(failure_groups, list)
        else []
    )
    if groups:
        activity_failure_count = sum(
            group.get("count", 0)
            for group in groups
            if isinstance(group.get("count"), int)
        )
        latest_failure = max(
            (str(group.get("last_failure_at", "")) for group in groups), default="none"
        )
        activity_successes = value.get("activity_success_count")
        eligible = (
            activity_successes + activity_failure_count
            if isinstance(activity_successes, int)
            else 0
        )
        failure_rate = (
            _percentage(activity_failure_count / eligible) if eligible else "N/A"
        )
        lines.extend(
            [
                "    Failures (activity period):",
                f"      Rate: {failure_rate}",
                f"      Count: {activity_failure_count}",
                f"      Last: {latest_failure}",
                "      By workflow:",
            ]
        )
        lines.extend(
            f"        {group.get('name', 'unknown')}: {group.get('count', 0)}; "
            f"last {group.get('last_failure_at', 'unknown')}"
            for group in groups
        )
    branches = value.get("failure_branches")
    if isinstance(branches, Mapping):
        lines.append("    Failures by branch:")
        for label, branch in (
            ("Default branch", branches.get("default_branch")),
            ("Non-default branches", branches.get("non_default_branches")),
            ("Unknown branch", branches.get("unknown_branch")),
        ):
            if isinstance(branch, Mapping):
                lines.append(
                    f"      {label}: {branch.get('count', 0)}; "
                    f"last {branch.get('last_failure_at') or 'none'}"
                )
                workflows = branch.get("workflows")
                if isinstance(workflows, list):
                    lines.extend(
                        f"        {workflow.get('name', 'unknown')}: "
                        f"{workflow.get('count', 0)}; last "
                        f"{workflow.get('last_failure_at', 'unknown')}"
                        for workflow in workflows
                        if isinstance(workflow, Mapping)
                    )
    return "\n".join(lines)


def _percentage(value: object) -> str:
    return f"{value * 100:g}%" if isinstance(value, float) else "N/A"


def _workflow_table_metric(
    result: RepoResult, workflow: object, key: str, *, percentage: bool = False
) -> object:
    if not isinstance(workflow, Mapping):
        return display_metric(result, "workflow", workflow)
    value = workflow.get(key)
    return _percentage(value) if percentage else value


@dataclass(frozen=True, slots=True)
class ActivityMode:
    """Discoverable definition for activity reporting."""

    name: str = "activity"
    combine_key: str = "040"

    @property
    def command(self) -> click.Command:
        return activity

    def new_collection(self, options: dict) -> ActivityCollectionReport:
        del options
        return ActivityCollectionReport()

    def new_processor(self, owner, repo, gh, monitor, options, *, owner_type=None):
        return ActivityRepoProcessor(
            owner, repo, gh, monitor, options, owner_type=owner_type
        )


MODE = ActivityMode()


@click.command()
@click.option("--plain", "format_plain", is_flag=True, default=False)
@click.option("--table", "format_table", is_flag=True, default=False)
@click.option("--json", "format_json", is_flag=True, default=False)
@click.option(
    "--since",
    type=str,
    default=None,
    callback=_validate_since,
    help="Activity window start: ISO date/time, N days/weeks/months/years, or this/last period",
)
@click.option(
    "--stale-days",
    type=click.IntRange(min=1),
    default=30,
    show_default=True,
    help="Days without pull-request activity before it is stale",
)
@click.option(
    "--depth",
    type=click.IntRange(min=0),
    default=100,
    show_default=True,
    help="Dependabot abandonment-search depth; 0 is unlimited",
)
@click.option("--output", type=click.Path(dir_okay=False, path_type=Path), default=None)
@click.pass_context
def activity(
    ctx: click.Context,
    format_plain: bool,
    format_table: bool,
    format_json: bool,
    since: str | None,
    stale_days: int,
    depth: int,
    output: Path | None,
) -> None:
    """Scan repository activity."""
    selected_format = output_format(
        plain=format_plain, table=format_table, json_format=format_json
    )
    options = {
        "format": selected_format,
        "since": since,
        "stale_days": stale_days,
        "depth": depth,
    }
    try:
        collection = asyncio.run(run_mode(ctx.obj["cfg"], MODE, options))
    except FatalError as error:
        log.error(error.message)
        sys.exit(error.exit_code)
    write_report(collection.render(selected_format), output)
    if getattr(collection, "exit_code", 0) == 4:
        log.error("rate limited; wrote incomplete report")
        sys.exit(4)
    if getattr(collection, "exit_code", 0) == 8:
        log.error(
            "unavailable explicit repository; wrote report with missing expected data"
        )
        sys.exit(8)
